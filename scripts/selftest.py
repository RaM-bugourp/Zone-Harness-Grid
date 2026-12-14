#!/usr/bin/env python3
"""Destructive security regression tests, isolated in temporary copies."""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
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


def tree_snapshot(root: Path) -> dict[str, tuple[int, int, str]]:
    return {
        path.relative_to(root).as_posix(): (path.stat().st_size, path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
        for path in root.rglob("*") if path.is_file()
    }


def workspace_command(root: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(root / "scripts" / "workspace.py"), *arguments],
        cwd=root,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        encoding="utf-8",
        errors="replace",
    )


def check_workspace_tool(root: Path, base: Path) -> None:
    missing = base / "missing-target"
    refused = workspace_command(root, "init", str(missing))
    if refused.returncode == 0 or missing.exists():
        raise AssertionError("workspace init did not require an existing target")

    for mode in ("native", "adapter", "minimal"):
        target = base / f"mode-{mode}"
        target.mkdir()
        initialized = workspace_command(root, "init", str(target), "--mode", mode)
        if initialized.returncode != 0:
            raise AssertionError(f"{mode} initialization failed:\n{initialized.stdout}")
        manifest = target / ".workbench" / "MANIFEST.json"
        handoff = target / ".workbench" / "tasks" / "HANDOFF.md"
        if not manifest.is_file() or not handoff.is_file():
            raise AssertionError(f"{mode} did not write manifest and HANDOFF")
        if mode == "minimal" and (target / ".workbench" / "plans" / "PROJECT-PLAN.md").exists():
            raise AssertionError("minimal mode leaked the full planning template")
        verified = workspace_command(root, "verify", str(target))
        if verified.returncode != 0:
            raise AssertionError(f"{mode} verification failed:\n{verified.stdout}")
        before = tree_snapshot(target)
        inspected = workspace_command(root, "inspect", str(target))
        planned = workspace_command(root, "upgrade-plan", str(target))
        after = tree_snapshot(target)
        try:
            inspection = json.loads(inspected.stdout)
        except json.JSONDecodeError as error:
            raise AssertionError(f"{mode} inspect did not return JSON: {error}") from error
        required_inspect = {"git", "governance_entries", "collisions", "reparse_points", "legacy"}
        if not required_inspect.issubset(inspection):
            raise AssertionError(f"{mode} inspect omitted required discovery fields")
        if inspected.returncode != 0 or planned.returncode != 0 or before != after:
            raise AssertionError(f"{mode} inspect/upgrade-plan was not read-only")

    target = base / "mode-native"
    task = target / ".workbench" / "tasks" / "TASK-CARD.md"
    handoff = target / ".workbench" / "tasks" / "HANDOFF.md"
    task.write_text(task.read_text(encoding="utf-8") + "\nlocal edit\n", encoding="utf-8")
    handoff.write_text(handoff.read_text(encoding="utf-8") + "\nlocal edit\n", encoding="utf-8")
    handoff_source = root / "templates" / "HANDOFF.md"
    acceptance_source = root / "templates" / "ACCEPTANCE.md"
    handoff_original = handoff_source.read_text(encoding="utf-8")
    acceptance_original = acceptance_source.read_text(encoding="utf-8")
    handoff_source.write_text(handoff_original + "\ncandidate edit\n", encoding="utf-8")
    acceptance_source.write_text(acceptance_original + "\ncandidate edit\n", encoding="utf-8")
    try:
        planned = workspace_command(root, "upgrade-plan", str(target))
        expected_classes = (
            "preserve-local\ttasks/TASK-CARD.md",
            "update\tacceptance/ACCEPTANCE.md",
            "review\ttasks/HANDOFF.md",
        )
        if any(value not in planned.stdout for value in expected_classes):
            raise AssertionError("upgrade-plan did not produce all three-way local/candidate classifications")
    finally:
        handoff_source.write_text(handoff_original, encoding="utf-8")
        acceptance_source.write_text(acceptance_original, encoding="utf-8")
    task.write_text("credential gh" + "p_" + "A" * 32 + "\n", encoding="utf-8")
    failed = workspace_command(root, "verify", str(target))
    if failed.returncode == 0:
        raise AssertionError("workspace verify missed sensitive managed content")

    semantic = base / "semantic-negative"
    semantic.mkdir()
    initialized = workspace_command(root, "init", str(semantic), "--mode", "native")
    if initialized.returncode != 0:
        raise AssertionError(f"semantic fixture initialization failed:\n{initialized.stdout}")
    semantic_task = semantic / ".workbench" / "tasks" / "TASK-CARD.md"
    semantic_task.write_text(semantic_task.read_text(encoding="utf-8") + "\n<UNRESOLVED-VALUE>\n", encoding="utf-8")
    unresolved = workspace_command(root, "verify", str(semantic))
    if unresolved.returncode == 0 or "unresolved placeholder" not in unresolved.stdout:
        raise AssertionError("workspace verify missed an unresolved placeholder in customized content")

    semantic_index = semantic / ".workbench" / "memory" / "INDEX.md"
    semantic_index.write_text(
        semantic_index.read_text(encoding="utf-8")
        + "\n| Demo | `projects/MISSING.md` | summary | CURRENT | 2026-12-14 | source |\n",
        encoding="utf-8",
    )
    inconsistent = workspace_command(root, "verify", str(semantic))
    if inconsistent.returncode == 0 or "memory index page missing or unsafe" not in inconsistent.stdout:
        raise AssertionError("workspace verify missed an inconsistent memory index")

    duplicate = base / "duplicate-manifest"
    duplicate.mkdir()
    initialized = workspace_command(root, "init", str(duplicate), "--mode", "minimal")
    if initialized.returncode != 0:
        raise AssertionError(f"duplicate fixture initialization failed:\n{initialized.stdout}")
    manifest_path = duplicate / ".workbench" / "MANIFEST.json"
    manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest_data["managed_files"].append(dict(manifest_data["managed_files"][0]))
    manifest_path.write_text(json.dumps(manifest_data), encoding="utf-8")
    duplicate_result = workspace_command(root, "verify", str(duplicate))
    if duplicate_result.returncode == 0 or "duplicate managed path" not in duplicate_result.stdout:
        raise AssertionError("workspace verify missed a duplicate manifest path")

    partial = base / "partial-initialization"
    partial.mkdir()
    (partial / ".gitignore").write_bytes(b"\xff")
    interrupted = workspace_command(root, "init", str(partial), "--mode", "native")
    if interrupted.returncode == 0 or (partial / ".workbench").exists():
        raise AssertionError("workspace init did not preflight an invalid target .gitignore before writing")
    partial_verify = workspace_command(root, "verify", str(partial))
    if partial_verify.returncode == 0 or "missing workspace manifest" not in partial_verify.stdout:
        raise AssertionError("workspace verify did not clearly reject an uninitialized target")

    legacy_target = base / "legacy"
    legacy_target.mkdir()
    seeded = workspace_command(root, "init", str(legacy_target), "--mode", "native")
    if seeded.returncode != 0:
        raise AssertionError(f"legacy fixture initialization failed:\n{seeded.stdout}")
    (legacy_target / ".workbench" / "MANIFEST.json").unlink()
    (legacy_target / ".gitignore").unlink()
    legacy_workbench = legacy_target / ".workbench"
    legacy_task = legacy_workbench / "tasks" / "TASK-CARD.md"
    legacy_task.write_text("legacy local task\n", encoding="utf-8")
    (legacy_workbench / "LOCAL-NOTES.md").write_text("preserve me\n", encoding="utf-8")
    before_adopt = tree_snapshot(legacy_target)
    inspection = workspace_command(root, "inspect", str(legacy_target))
    after_inspect = tree_snapshot(legacy_target)
    inspected = json.loads(inspection.stdout)
    if not inspected["legacy"]["detected"] or "LOCAL-NOTES.md" not in inspected["legacy"]["unknown_files"] or before_adopt != after_inspect:
        raise AssertionError("legacy inspect did not detect workspace read-only")
    pre_verify = workspace_command(root, "verify", str(legacy_target))
    if pre_verify.returncode == 0:
        raise AssertionError("manifest-less legacy verify unexpectedly passed")
    adopted = workspace_command(root, "adopt", str(legacy_target), "--mode", "native")
    if adopted.returncode != 0:
        raise AssertionError(f"legacy adoption failed:\n{adopted.stdout}")
    after_adopt = tree_snapshot(legacy_target)
    changed = set(after_adopt).symmetric_difference(before_adopt)
    if changed != {".workbench/MANIFEST.json"} or legacy_task.read_text(encoding="utf-8") != "legacy local task\n":
        raise AssertionError("legacy adoption changed files other than the new manifest")
    adopted_verify = workspace_command(root, "verify", str(legacy_target))
    adopted_plan = workspace_command(root, "upgrade-plan", str(legacy_target))
    if adopted_verify.returncode != 0 or "review\tSTART-HERE.md" not in adopted_plan.stdout or "review\ttasks/TASK-CARD.md" not in adopted_plan.stdout:
        raise AssertionError("adopted legacy workspace was not verified or conservatively classified")
    second_adopt = workspace_command(root, "bootstrap", str(legacy_target))
    if second_adopt.returncode == 0:
        raise AssertionError("legacy bootstrap overwrote an existing manifest")

    # Stable CLI JSON/stdout/stderr contract, Unicode paths, Git states, and credential redaction.
    contract = base / "目标 path with spaces"
    contract.mkdir()
    run_command(["git", "init", "-q", str(contract)], base)
    run_command(["git", "-C", str(contract), "remote", "add", "origin", "https://user:supersecret@example.invalid/org/repo.git?token=hidden"], base)
    inspected = workspace_command(root, "inspect", str(contract), "--json")
    if inspected.returncode != 0 or inspected.stderr or "supersecret" in inspected.stdout or "token=hidden" in inspected.stdout or str(contract) in inspected.stdout:
        raise AssertionError("inspect JSON leaked stderr, credentials, query data, or absolute target path")
    contract_json = json.loads(inspected.stdout)
    if contract_json["git"]["branch"] != "UNBORN" or contract_json["git"]["scope"] != "root":
        raise AssertionError("inspect did not classify an unborn Git root")
    initialized = workspace_command(root, "init", str(contract), "--mode", "minimal", "--json")
    if initialized.returncode != 0 or initialized.stderr or json.loads(initialized.stdout)["status"] != "initialized":
        raise AssertionError("init JSON contract failed")
    verified = workspace_command(root, "verify", str(contract), "--json")
    planned = workspace_command(root, "upgrade-plan", str(contract), "--mode", "native", "--json")
    if verified.returncode != 0 or verified.stderr or planned.returncode != 0 or planned.stderr:
        raise AssertionError("verify/upgrade-plan JSON contract failed")
    plan_json = json.loads(planned.stdout)
    if not plan_json["read_only"] or not any(item["class"] == "add" for item in plan_json["entries"]):
        raise AssertionError("minimal-to-native plan did not report additive read-only changes")
    downgrade = workspace_command(root, "upgrade-plan", str(target), "--mode", "minimal", "--json")
    if downgrade.returncode != 3 or downgrade.stderr or json.loads(downgrade.stdout)["code"] != 3:
        raise AssertionError("mode downgrade did not fail with the stable conflict exit code")
    customized = contract / ".workbench" / "tasks" / "TASK-CARD.md"
    customized.write_text(customized.read_text(encoding="utf-8") + "\ncustom marker\n", encoding="utf-8")
    unmanaged = contract / ".workbench" / "LOCAL-NOTES.md"
    unmanaged.write_text("preserve unmanaged\n", encoding="utf-8")
    promoted = workspace_command(root, "reset", str(contract), "--mode", "native", "--confirm-reset", "--json")
    if promoted.returncode != 0 or "custom marker" in customized.read_text(encoding="utf-8") or unmanaged.read_text(encoding="utf-8") != "preserve unmanaged\n":
        raise AssertionError("explicit mode promotion did not replace managed content while preserving unmanaged content")
    promoted_manifest = json.loads((contract / ".workbench" / "MANIFEST.json").read_text(encoding="utf-8"))
    if promoted_manifest["mode"] != "native" or "- 选定模式: `native`" not in (contract / ".workbench" / "WORKSPACE-MODE.md").read_text(encoding="utf-8"):
        raise AssertionError("mode promotion did not bind manifest and rendered mode mapping")
    no_git = base / "plain-no-git"
    no_git.mkdir()
    old_ceiling = os.environ.get("GIT_CEILING_DIRECTORIES")
    os.environ["GIT_CEILING_DIRECTORIES"] = str(no_git.parent)
    try:
        no_git_json = json.loads(workspace_command(root, "inspect", str(no_git), "--json").stdout)
    finally:
        if old_ceiling is None:
            os.environ.pop("GIT_CEILING_DIRECTORIES", None)
        else:
            os.environ["GIT_CEILING_DIRECTORIES"] = old_ceiling
    if no_git_json["git"]["is_repository"]:
        raise AssertionError("inspect misclassified a non-Git target")
    nested = contract / "nested"
    nested.mkdir()
    nested_json = json.loads(workspace_command(root, "inspect", str(nested), "--json").stdout)
    if nested_json["git"]["scope"] != "nested":
        raise AssertionError("inspect did not classify a nested Git target")

    # Manifest identity, digest, source/path, duplicate source, and case-folding checks.
    manifest_cases = [
        ("framework", lambda data: data.__setitem__("framework", "Other"), "framework identity mismatch"),
        ("digest", lambda data: data["managed_files"][0].__setitem__("installed_sha256", "bad"), "invalid installed_sha256"),
        ("source-binding", lambda data: data["managed_files"][0].__setitem__("source", data["managed_files"][1]["source"]), "source/path binding mismatch"),
        ("case-path", lambda data: data["managed_files"].append({**data["managed_files"][0], "path": data["managed_files"][0]["path"].swapcase()}), "case conflict"),
    ]
    for label, mutation, expected in manifest_cases:
        fixture = base / f"manifest-{label}"
        fixture.mkdir()
        if workspace_command(root, "init", str(fixture), "--mode", "minimal").returncode != 0:
            raise AssertionError(f"failed to seed manifest case {label}")
        fixture_manifest = fixture / ".workbench" / "MANIFEST.json"
        data = json.loads(fixture_manifest.read_text(encoding="utf-8"))
        mutation(data)
        fixture_manifest.write_text(json.dumps(data), encoding="utf-8")
        result = workspace_command(root, "verify", str(fixture), "--json")
        if result.returncode == 0 or expected not in result.stdout:
            raise AssertionError(f"manifest integrity case was missed: {label}")

    # File/directory conflicts, lock contention, and rollback after a late .gitignore failure.
    conflict = base / "type-conflict"
    conflict.mkdir()
    (conflict / ".workbench").write_text("not a directory", encoding="utf-8")
    if workspace_command(root, "init", str(conflict)).returncode != 4:
        raise AssertionError("non-directory .workbench conflict was not diagnosed")
    locked = base / "locked"
    locked.mkdir()
    (locked / ".zone-harness-grid.lock").write_text(json.dumps({"operation": "test", "pid": 1}) + "\n", encoding="utf-8")
    if workspace_command(root, "init", str(locked), "--json").returncode != 3 or (locked / ".workbench").exists():
        raise AssertionError("concurrent-operation lock did not fail closed")
    rollback = base / "rollback"
    rollback.mkdir()
    original_ignore = b"original\n"
    (rollback / ".gitignore").write_bytes(original_ignore)
    workspace_script = root / "scripts" / "workspace.py"
    original_script = workspace_script.read_text(encoding="utf-8")
    hook = "        installed = True\n            atomic_write(ignore_path, ignore_data)"
    if hook not in original_script:
        raise AssertionError("rollback fault-injection hook not found")
    workspace_script.write_text(original_script.replace(hook, "        installed = True\n            raise OSError(\"injected late failure\")\n            atomic_write(ignore_path, ignore_data)"), encoding="utf-8")
    try:
        failed = workspace_command(root, "init", str(rollback), "--mode", "native")
    finally:
        workspace_script.write_text(original_script, encoding="utf-8")
    if failed.returncode != 4 or (rollback / ".workbench").exists() or (rollback / ".gitignore").read_bytes() != original_ignore:
        raise AssertionError("late initialization failure did not roll back workspace and .gitignore")

    print("WORKSPACE PASS: atomic rollback, type conflicts, lock contention, stable JSON/exit streams, Unicode paths, Git states, credential redaction, manifest integrity, mode expansion/downgrade safety, lifecycle and upgrade classifications")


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
    environment = shutil.which("env")
    if shell and environment:
        yield "POSIX sh", [environment, f"PYTHON={sys.executable}", shell, str(root / "scripts" / "init-workspace.sh"), str(target)], "--force"


def check_initializer(label: str, command: list[str], root: Path, target: Path) -> None:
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
    print(f"INIT PASS: {label}; fresh and collision fail-closed")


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

    with tempfile.TemporaryDirectory(prefix="pwf-workspace-") as temporary:
        root = Path(temporary) / "framework"
        copy_framework(root)
        base = Path(temporary) / "targets"
        base.mkdir()
        check_workspace_tool(root, base)

    initializers_run = 0
    with tempfile.TemporaryDirectory(prefix="pwf-init-") as temporary:
        base = Path(temporary)
        root = base / "framework"
        copy_framework(root)
        for index, (label, command, force_flag) in enumerate(init_commands(root, base / "unused")):
            target = base / f"target-{index}"
            target.mkdir()
            if label == "PowerShell":
                command[-1] = str(target)
            else:
                command[-1] = str(target)
            check_initializer(label, command, root, target)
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

    print(f"SELFTEST PASS: positive, {len(cases) + 1} negative attempted, workspace isolation, {initializers_run} thin-wrapper paths, exact {len(PAYLOAD_FILES)}-file manifest and determinism checks")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except AssertionError as error:
        print(f"SELFTEST FAIL: {error}", file=sys.stderr)
        sys.exit(1)
