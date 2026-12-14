#!/usr/bin/env python3
"""Validate the portable framework using only the Python standard library."""
from __future__ import annotations

import re
import stat
import sys
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from payload import MAX_PAYLOAD_BYTES, PAYLOAD_FILES, allowed_local_file, payload_paths

ROOT = SCRIPT_DIR.parent
PLACEHOLDERS = {
    "${MAIN_PROVIDER}", "${MAIN_MODEL}", "${WORKER_PROVIDER}", "${WORKER_MODEL}"
}
SEMVER_RE = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
SCANNER_BLOCK_RE = re.compile(
    r"(?ms)^\s*# scanner-signatures-start\n.*?^\s*# scanner-signatures-end\n"
)


def github_slug(text: str, counts: dict[str, int]) -> str:
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    text = re.sub(r"[\s]+", "-", text)
    text = re.sub(r"[^\w\-\u4e00-\u9fff]", "", text, flags=re.UNICODE)
    base = text.strip("-")
    number = counts.get(base, 0)
    counts[base] = number + 1
    return base if number == 0 else f"{base}-{number}"


def markdown_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    counts: dict[str, int] = {}
    fenced = False
    for line in text.splitlines():
        if re.match(r"^\s*(```|~~~)", line):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", line)
        if match:
            anchors.add(github_slug(match.group(1), counts))
    return anchors


def sensitive_patterns():
    # scanner-signatures-start
    # This exact marked block is removed only while scanning this source file.
    return [
        re.compile(r"(?i)\bgh" + r"[pousr]_[A-Za-z0-9]{20,}\b"),
        re.compile(r"(?i)\bgithub" + r"_pat_[A-Za-z0-9_]{20,}\b"),
        re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
        re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{16,}"),
        re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\b"),
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE" + r" KEY-----"),
        re.compile(r"(?im)\b(?:secret|token|password|passwd|api[_ -]?key)\b\s*[:=]\s*[\"']?(?!<|\$\{|\{\{|REDACTED\b|CHANGEME\b|EXAMPLE\b|PLACEHOLDER\b|\*{3,})[^\s\"'`;#]{8,}"),
    ]
    # scanner-signatures-end


def path_patterns():
    # scanner-signatures-start
    return [
        re.compile(r"(?i)(?<![A-Za-z0-9<])(?:[A-Z]:[\\/])"),
        re.compile(r"(?m)(?:^|[\s`\"'(])\\{2,}[^\s\\]+\\+[^\s]+"),
        re.compile(r"(?i)\bfile://(?:/|localhost/)[^\s)>]+"),
        re.compile(r"/(?:home|Users)/[^/<\s]+/"),
    ]
    # scanner-signatures-end


def scan_sensitive(name: str, text: str, errors: list[str]) -> None:
    if name in {"scripts/verify-framework.py", "scripts/selftest.py", "scripts/workspace.py"}:
        text = SCANNER_BLOCK_RE.sub("", text)
    for pattern in path_patterns() + sensitive_patterns():
        if pattern.search(text):
            errors.append(f"forbidden sensitive/path pattern: {name}")
            return


def is_link_or_reparse(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except OSError:
        return False
    attributes = getattr(metadata, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return path.is_symlink() or bool(attributes & reparse_flag)


def payload_uses_link(path: Path) -> bool:
    current = path
    while current != ROOT:
        if is_link_or_reparse(current):
            return True
        if ROOT not in current.parents:
            return True
        current = current.parent
    return is_link_or_reparse(ROOT)


def main() -> int:
    errors: list[str] = []
    manifest = set(PAYLOAD_FILES)
    for name, path in payload_paths(ROOT):
        if payload_uses_link(path):
            errors.append(f"payload path uses symlink or reparse point: {name}")
        elif not path.is_file():
            errors.append(f"missing required file: {name}")

    for path in sorted(ROOT.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT).as_posix()
        parts = path.relative_to(ROOT).parts
        if ".git" in parts:
            continue
        if "cache" in parts or ".cache" in parts or "__pycache__" in parts:
            errors.append(f"forbidden cache file: {relative}")
        elif relative not in manifest and not allowed_local_file(relative):
            errors.append(f"unknown file outside payload manifest: {relative}")

    texts: dict[Path, str] = {}
    for name, path in payload_paths(ROOT):
        if payload_uses_link(path) or not path.is_file():
            continue
        size = path.stat().st_size
        if size > MAX_PAYLOAD_BYTES:
            errors.append(f"payload file too large: {name} ({size} bytes)")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"not UTF-8 text: {name}")
            continue
        texts[path] = text
        scan_sensitive(name, text, errors)

    evidence = ROOT / "EVIDENCE.md"
    if evidence.is_file():
        try:
            evidence_text = evidence.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append("not UTF-8 text: EVIDENCE.md")
        else:
            scan_sensitive("EVIDENCE.md", evidence_text, errors)

    version = texts.get(ROOT / "VERSION", "").strip()
    if not SEMVER_RE.fullmatch(version):
        errors.append("VERSION must be a plain MAJOR.MINOR.PATCH value")

    combined = "\n".join(texts.values())
    for placeholder in sorted(PLACEHOLDERS):
        if placeholder not in combined:
            errors.append(f"missing routing placeholder: {placeholder}")

    link_re = re.compile(r"(?<!!)\[[^\]]*\]\(([^)]+)\)")
    for path, text in texts.items():
        if path.suffix.lower() != ".md":
            continue
        for raw in link_re.findall(text):
            cleaned = raw.strip().strip("<>")
            target, separator, fragment = cleaned.partition("#")
            if "://" in target or target.startswith("mailto:"):
                continue
            resolved = path
            if target:
                pure = PurePosixPath(unquote(target))
                if pure.is_absolute() or ".." in pure.parts:
                    errors.append(f"non-relative or escaping link in {path.relative_to(ROOT).as_posix()}: {raw}")
                    continue
                resolved = path.parent.joinpath(*pure.parts)
            if not resolved.exists():
                errors.append(f"broken relative link in {path.relative_to(ROOT).as_posix()}: {raw}")
            elif separator and fragment and resolved.suffix.lower() == ".md":
                try:
                    destination_text = texts.get(resolved) or resolved.read_text(encoding="utf-8")
                except (UnicodeDecodeError, OSError):
                    continue
                if unquote(fragment).lower() not in markdown_anchors(destination_text):
                    errors.append(f"broken Markdown anchor in {path.relative_to(ROOT).as_posix()}: {raw}")

    if errors:
        print("FAIL")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"PASS: {len(texts)} UTF-8 payload files; manifest, links/reparse points, links/anchors, version, placeholders, size and sensitive-data rules verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())
