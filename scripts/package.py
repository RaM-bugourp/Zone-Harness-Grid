#!/usr/bin/env python3
"""Create a deterministic ZIP and checksum using only the standard library."""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from payload import MAX_PAYLOAD_BYTES, payload_paths

ROOT = SCRIPT_DIR.parent
RELEASE = ROOT / "release"
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
SEMVER_RE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def release_paths() -> tuple[str, Path]:
    if not SEMVER_RE.fullmatch(VERSION):
        raise RuntimeError("VERSION must be a plain MAJOR.MINOR.PATCH value")
    name = f"zone-harness-grid-{VERSION}.zip"
    return name, RELEASE / name


def payload():
    for name, path in payload_paths(ROOT):
        if path.is_symlink() or not path.is_file() or path.stat().st_size > MAX_PAYLOAD_BYTES:
            raise RuntimeError(f"invalid payload manifest entry: {name}")
        yield path, name


def main() -> int:
    try:
        zip_name, zip_path = release_paths()
    except RuntimeError as error:
        print(f"Refusing to package: {error}", file=sys.stderr)
        return 1
    result = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify-framework.py")])
    if result.returncode != 0:
        print("Refusing to package: framework verification failed", file=sys.stderr)
        return 1
    RELEASE.mkdir(exist_ok=True)
    temporary = RELEASE / (zip_name + ".tmp")
    if temporary.exists():
        temporary.unlink()
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path, name in payload():
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = (0o100644 & 0xFFFF) << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    temporary.replace(zip_path)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    (RELEASE / "SHA256SUMS.txt").write_text(f"{digest}  {zip_name}\n", encoding="utf-8", newline="\n")
    print(f"Created {zip_path.relative_to(ROOT).as_posix()} ({digest})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
