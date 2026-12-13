#!/usr/bin/env python3
"""Destructive security regression tests, isolated in temporary copies."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))
from payload import PAYLOAD_FILES

ROOT = SCRIPT_DIR.parent


def run(root: Path, script: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(root / "scripts" / script)],
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )


def run_command(command: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )


def copy_framework(destination: Path) -> None:
    for name in PAYLOAD_FILES:
        source = ROOT.joinpath(*name.split("/"))
        target = destination.joinpath(*name.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    evidence = ROOT / "EVIDENCE.md"
    if evidence.is_file():
        shutil.copy2(evidence, destination / "EVIDENCE.md")


def expect_failure(label: str, mutate) -> None:
    with tempfile.TemporaryDirectory(prefix="pwf-negative-") as temporary:
        root = Path(temporary) / "framework"
        copy_framework(root)
        mutate(root)
        result = run(root, "verify-framework.py")
        if result.returncode == 0:
            raise AssertionError(f"negative test unexpectedly passed: {label}")
        print(f"NEGATIVE PASS: {label}")


def append_start(root: Path, value: str) -> None:
    path = root / "START-HERE.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n" + value + "\n", encoding="utf-8")


def inject_scanner_source(root: Path) -> None:
    path = root / "scripts" / "selftest.py"
    path.write_text(path.read_text(encoding="utf-8") + "\n# credential gh" + "p_" + "A" * 32 + "\n", encoding="utf-8")


def replace_with_payload_link(root: Path) -> None:
    external = root.parent / "outside-templates"
    shutil.copytree(root / "templates", external)
    shutil.rmtree(root / "templates")
    if os.name == "nt":
        result = run_command(["cmd.exe", "/d", "/c", "mklink", "/J", str(root / "templates"), str(external)], root)
        if result.returncode != 0:
            raise OSError(result.stdout.strip())
    else:
        (root / "templates").symlink_to(external, target_is_directory=True)


def init_commands(root: Path, target: Path):
    powershell = shutil.which("powershell.exe") or shutil.which("powershell") or shutil.which("pwsh")
    if powershell:
        yield "PowerShell", [
            powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(root / "scripts" / "init-workspace.ps1"),
            "-Target",
            str(target),
        ], "-Force"
    shell = shutil.which("sh")
    if shell:
        yield "POSIX sh", [shell, str(root / "scripts" / "init-workspace.sh"), str(target)], "--force"


def check_initializer(label: str, command: list[str], force_flag: str, root: Path, target: Path) -> None:
    first = run_command(command, root)
    if first.returncode != 0:
        raise AssertionError(f"{label} initialization failed:\n{first.stdout}")
    expected = target / ".workbench" / "plans" / "PROJECT-PLAN.md"
    if not expected.is_file():
        raise AssertionError(f"{label} did not create the expected layout")

    sentinel = target / ".workbench" / "AGENTS.md"
    sentinel.write_text("sentinel\n", encoding="utf-8")
    before = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    collision = run_command(command, root)
    after = hashlib.sha256(sentinel.read_bytes()).hexdigest()
    if collision.returncode == 0 or before != after:
        raise AssertionError(f"{label} did not fail closed on collision")

    forced = command.copy()
    if force_flag == "-Force":
        forced.append(force_flag)
    else:
        forced = forced[:-1] + [force_flag, forced[-1]]
    replacement = run_command(forced, root)
    if replacement.returncode != 0 or sentinel.read_text(encoding="utf-8") == "sentinel\n":
        raise AssertionError(f"{label} explicit force did not replace managed content")
    print(f"INIT PASS: {label}; fresh, collision fail-closed, explicit force")


def main() -> int:
    positive = run(ROOT, "verify-framework.py")
    if positive.returncode != 0:
        print(positive.stdout, end="")
        raise AssertionError("source verification failed")
    print("POSITIVE PASS: source verification")

    # scanner-signatures-start
    # These exact test builders are removed only while scanning this source file.
    cases = [
        ("nested Windows absolute", lambda root: append_start(root, "nested path " + "X:" + "\\private\\file.txt")),
        ("UNC path", lambda root: append_start(root, "share " + "\\" * 2 + "server\\private\\file.txt")),
        ("file URI", lambda root: append_start(root, "uri " + "file:" + "///private/device/file.txt")),
        ("GitHub token", lambda root: append_start(root, "credential " + "gh" + "p_" + "A" * 32)),
        ("PEM private key", lambda root: append_start(root, "-----BEGIN " + "PRIVATE KEY-----")),
        ("secret assignment", lambda root: append_start(root, "password=" + "actualvalue123")),
        ("bad Markdown anchor", lambda root: append_start(root, "[bad](POLICY.md#does-not-exist)")),
        ("cache file", lambda root: (root / ".cache").mkdir() or (root / ".cache" / "x.txt").write_text("x", encoding="utf-8")),
        ("unsafe VERSION", lambda root: (root / "VERSION").write_text("../1.0.2\n", encoding="utf-8")),
        ("scanner source credential", inject_scanner_source),
    ]
    # scanner-signatures-end
    for label, mutation in cases:
        expect_failure(label, mutation)

    try:
        expect_failure("payload symlink or reparse point", replace_with_payload_link)
    except (OSError, NotImplementedError) as error:
        print(f"NEGATIVE NOT-RUN: payload symlink or reparse point ({error})")

    initializers_run = 0
    with tempfile.TemporaryDirectory(prefix="pwf-init-") as temporary:
        base = Path(temporary)
        root = base / "framework"
        copy_framework(root)
        for index, (label, command, force_flag) in enumerate(init_commands(root, base / "unused")):
            target = base / f"target-{index}"
            if label == "PowerShell":
                command[-1] = str(target)
            else:
                command[-1] = str(target)
            check_initializer(label, command, force_flag, root, target)
            initializers_run += 1
    if initializers_run == 0:
        print("INIT NOT-RUN: no supported PowerShell or POSIX shell found")

    with tempfile.TemporaryDirectory(prefix="pwf-package-") as temporary:
        root = Path(temporary) / "framework"
        copy_framework(root)
        first = run(root, "package.py")
        if first.returncode != 0:
            raise AssertionError(f"first package failed:\n{first.stdout}")
        version = (root / "VERSION").read_text(encoding="utf-8").strip()
        archive = root / "release" / f"zone-harness-grid-{version}.zip"
        digest1 = hashlib.sha256(archive.read_bytes()).hexdigest()
        with zipfile.ZipFile(archive) as zipped:
            names = zipped.namelist()
        if names != list(PAYLOAD_FILES):
            raise AssertionError("ZIP entries differ from the exact payload manifest")
        second = run(root, "package.py")
        digest2 = hashlib.sha256(archive.read_bytes()).hexdigest()
        if second.returncode != 0 or digest1 != digest2:
            raise AssertionError("package output is not deterministic in this toolchain")
        print(f"PACKAGE PASS: exact {len(names)}-file manifest; same-toolchain deterministic SHA-256 {digest1}")

    print(f"SELFTEST PASS: positive, {len(cases) + 1} negative attempted, {initializers_run} initializer paths, manifest and determinism checks")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as error:
        print(f"SELFTEST FAIL: {error}", file=sys.stderr)
        sys.exit(1)
