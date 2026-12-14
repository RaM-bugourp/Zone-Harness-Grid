#!/usr/bin/env python3
"""Inspect, initialize, verify, and plan upgrades for a Zone-Harness-Grid workspace."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from datetime import date
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit, urlunsplit

sys.dont_write_bytecode = True
SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
MANIFEST_NAME = "MANIFEST.json"
MANIFEST_SCHEMA = 1
FRAMEWORK_NAME = "Zone-Harness-Grid"
MODES = ("native", "adapter", "minimal")
MODE_RANK = {"minimal": 0, "adapter": 1, "native": 2}
EXIT_OK = 0
EXIT_VERIFY = 1
EXIT_USAGE = 2
EXIT_CONFLICT = 3
EXIT_INVALID = 4
LOCK_NAME = ".zone-harness-grid.lock"
PLACEHOLDER_RE = re.compile(r"<(?:[A-Z][A-Z0-9]*(?:[-_/ ][A-Z0-9]+)+|AC|COMMAND|CONTEXT|EVIDENCE|ENV|FLOW|OWNER|PRODUCER|CONSUMER|PROJECT|SOURCE|SUBJECT|VERSION)>")
STATUS_VALUES = {"CURRENT", "STALE", "UNKNOWN"}
PRIVATE_IGNORES = (
    ".env",
    ".env.*",
    "!.env.example",
    ".workbench/evidence/private/",
    ".workbench/runtime/private/",
    "*.key",
    "*.pem",
    "*.p12",
    "*.sqlite*",
)
IGNORE_BEGIN = "# zone-harness-grid-private-start"
IGNORE_END = "# zone-harness-grid-private-end"
COPIES = (
    ("START-HERE.md", "START-HERE.md", ("native", "adapter", "minimal")),
    ("POLICY.md", "POLICY.md", ("native", "adapter", "minimal")),
    ("WORKSPACE-LAYOUT.md", "WORKSPACE-LAYOUT.md", ("native", "adapter", "minimal")),
    ("WORKSPACE-MODES.md", "WORKSPACE-MODES.md", ("native", "adapter", "minimal")),
    ("MODEL-ROUTING.md", "MODEL-ROUTING.md", ("native", "adapter", "minimal")),
    ("MEMORY-PROTOCOL.md", "MEMORY-PROTOCOL.md", ("native", "adapter", "minimal")),
    ("SECURITY.md", "SECURITY.md", ("native", "adapter", "minimal")),
    ("templates/AGENTS.md", "AGENTS.md", ("native", "adapter", "minimal")),
    ("templates/WORKSPACE-MODE.md", "WORKSPACE-MODE.md", ("native", "adapter", "minimal")),
    ("templates/PROJECT-PLAN.md", "plans/PROJECT-PLAN.md", ("native", "adapter")),
    ("templates/TASK-CARD.md", "tasks/TASK-CARD.md", ("native", "adapter", "minimal")),
    ("templates/HANDOFF.md", "tasks/HANDOFF.md", ("native", "adapter", "minimal")),
    ("templates/ACCEPTANCE.md", "acceptance/ACCEPTANCE.md", ("native", "adapter", "minimal")),
    ("templates/MEMORY.md", "memory/MEMORY.md", ("native", "adapter")),
    ("templates/LOG.md", "memory/LOG.md", ("native", "adapter")),
    ("templates/MEMORY-INDEX.md", "memory/INDEX.md", ("native", "adapter")),
    ("templates/PROJECT-MEMORY.md", "memory/projects/PROJECT.md", ("native", "adapter")),
    ("templates/RUNTIME-TRUTH.md", "runtime/RUNTIME-TRUTH.md", ("native", "adapter", "minimal")),
    ("templates/ENV.example", "ENV.example", ("native", "adapter")),
    ("templates/GITIGNORE.snippet", "GITIGNORE.snippet", ("native", "adapter", "minimal")),
)
REQUIRED_BY_MODE = {
    mode: tuple(destination for _, destination, modes in COPIES if mode in modes)
    for mode in MODES
}
# scanner-signatures-start
SENSITIVE_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b", re.I),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b", re.I),
    re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{16,}", re.I),
    re.compile(r"\beyJ[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\.[A-Za-z0-9_-]{6,}\b"),
    re.compile(r"\b(?:secret|token|password|passwd|api[_ -]?key)\b\s*[:=]\s*[\"']?(?!<|\$\{|\{\{|REDACTED\b|CHANGEME\b|EXAMPLE\b|PLACEHOLDER\b|\*{3,})[^\s\"'`;#]{8,}", re.I),
)
# scanner-signatures-end


def digest_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest_file(path: Path) -> str:
    return digest_bytes(path.read_bytes())


def link_or_reparse(path: Path) -> bool:
    try:
        metadata = path.lstat()
    except OSError:
        return False
    flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return path.is_symlink() or bool(getattr(metadata, "st_file_attributes", 0) & flag)


class WorkspaceError(ValueError):
    exit_code = EXIT_INVALID


class ConflictError(WorkspaceError):
    exit_code = EXIT_CONFLICT


class VerificationError(WorkspaceError):
    exit_code = EXIT_VERIFY


def display_path(path: Path, target: Path | None = None) -> str:
    """Avoid exposing a user's absolute path when a stable relative label exists."""
    if target is not None:
        try:
            relative = path.relative_to(target)
            return "." if not relative.parts else relative.as_posix()
        except ValueError:
            pass
    return path.name or "."


def ensure_target(value: str) -> Path:
    target = Path(value).expanduser().resolve()
    if not target.exists() or not target.is_dir():
        raise WorkspaceError("target directory must already exist")
    if link_or_reparse(target):
        raise WorkspaceError("target directory must not be a symlink or reparse point")
    return target


@contextmanager
def workspace_lock(target: Path, operation: str):
    lock = target / LOCK_NAME
    owner = {"operation": operation, "pid": os.getpid(), "created": int(time.time()), "nonce": uuid.uuid4().hex}
    try:
        descriptor = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as error:
        detail = "unknown owner"
        try:
            current = json.loads(lock.read_text(encoding="utf-8"))
            if isinstance(current, dict):
                detail = f"operation={current.get('operation', 'unknown')}, pid={current.get('pid', 'unknown')}"
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            pass
        raise ConflictError(f"another workspace operation is active ({detail}); remove {LOCK_NAME} only after confirming no operation is running") from error
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(owner, stream, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        yield
    finally:
        try:
            current = json.loads(lock.read_text(encoding="utf-8"))
            if current.get("nonce") == owner["nonce"]:
                lock.unlink()
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, AttributeError):
            pass


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def run_git(target: Path, *arguments: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "-C", str(target), *arguments],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def sanitize_remote_url(value: str) -> str:
    """Return only non-secret remote identity; never retain userinfo or query data."""
    if re.match(r"^[^/@:\s]+@[^/:\s]+:", value):
        host, path = value.split("@", 1)[1].split(":", 1)
        return f"ssh://{host}/{path}"
    parsed = urlsplit(value)
    if parsed.scheme and parsed.hostname:
        port = f":{parsed.port}" if parsed.port else ""
        return urlunsplit((parsed.scheme, f"{parsed.hostname}{port}", parsed.path, "", ""))
    if Path(value).is_absolute():
        return "local-path"
    return value.split("?", 1)[0].split("#", 1)[0]


def git_facts(target: Path) -> dict[str, object]:
    top = run_git(target, "rev-parse", "--show-toplevel")
    if top is None:
        return {"is_repository": False, "scope": None, "branch": None, "head": None, "remotes": []}
    branch = run_git(target, "symbolic-ref", "--quiet", "--short", "HEAD")
    head = run_git(target, "rev-parse", "HEAD")
    remote_text = run_git(target, "remote", "-v") or ""
    remotes = []
    for line in remote_text.splitlines():
        fields = line.split()
        if len(fields) >= 2:
            remotes.append({"name": fields[0], "url": sanitize_remote_url(fields[1]), "kind": fields[2].strip("()") if len(fields) > 2 else "unknown"})
    top_path = Path(top).resolve()
    scope = "root" if top_path == target else "nested"
    state = "UNBORN" if head is None else (branch or "DETACHED")
    return {"is_repository": True, "scope": scope, "branch": state, "head": head, "remotes": remotes}


def governance_entries(target: Path) -> list[str]:
    candidates = (
        "AGENTS.md", "CLAUDE.md", "README.md", "CONTRIBUTING.md", "SECURITY.md",
        ".github/copilot-instructions.md", ".github/CONTRIBUTING.md",
        ".workbench/AGENTS.md", ".workbench/START-HERE.md", ".workbench/POLICY.md",
    )
    return [relative for relative in candidates if target.joinpath(*relative.split("/")).is_file()]


def reparse_entries(target: Path) -> list[str]:
    entries: list[str] = []
    workbench = target / ".workbench"
    candidates = {workbench, target / ".gitignore", manifest_path(target)}
    for _, destination, _ in COPIES:
        path = workbench.joinpath(*destination.split("/"))
        candidates.add(path)
        candidates.update(path.parents)
    for path in candidates:
        if path == target.parent or target not in path.parents and path != target:
            continue
        if path.exists() and link_or_reparse(path):
            entries.append(path.relative_to(target).as_posix())
    return sorted(set(entries))


def incomplete_entries(target: Path) -> list[str]:
    prefixes = (".zone-harness-grid-stage-", ".zone-harness-grid-backup-", ".zone-harness-grid-failed-")
    try:
        return sorted(path.name for path in target.iterdir() if path.name.startswith(prefixes))
    except OSError:
        return []


def collision_entries(target: Path, mode: str) -> list[str]:
    workbench = target / ".workbench"
    return sorted(
        destination for _, destination, _ in selected_copies(mode)
        if workbench.joinpath(*destination.split("/")).exists()
    )


def legacy_detection(target: Path) -> dict[str, object]:
    workbench = target / ".workbench"
    manifest = manifest_path(target)
    known = []
    unknown = []
    if workbench.is_dir() and not link_or_reparse(workbench):
        known_destinations = {destination for _, destination, _ in COPIES}
        for path in workbench.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(workbench).as_posix()
            if relative == MANIFEST_NAME:
                continue
            (known if relative in known_destinations else unknown).append(relative)
    signals = ("START-HERE.md", "AGENTS.md", "tasks/TASK-CARD.md", "acceptance/ACCEPTANCE.md")
    detected = workbench.is_dir() and not manifest.exists() and any((workbench / item).is_file() for item in signals)
    return {"detected": detected, "known_files": sorted(known), "unknown_files": sorted(unknown)}


def manifest_path(target: Path) -> Path:
    return target / ".workbench" / MANIFEST_NAME


def load_manifest(target: Path) -> dict:
    path = manifest_path(target)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise WorkspaceError("missing workspace manifest") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise WorkspaceError(f"invalid UTF-8 JSON manifest: {error}") from error
    if not isinstance(value, dict):
        raise WorkspaceError("workspace manifest root must be an object")
    if value.get("schema") != MANIFEST_SCHEMA:
        raise WorkspaceError("unsupported workspace manifest schema")
    if value.get("framework") != FRAMEWORK_NAME:
        raise WorkspaceError("workspace manifest framework identity mismatch")
    if value.get("mode") not in MODES:
        raise WorkspaceError("unsupported workspace manifest mode")
    version = value.get("framework_version")
    if version != "UNKNOWN" and (not isinstance(version, str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", version)):
        raise WorkspaceError("invalid workspace manifest framework_version")
    if not isinstance(value.get("managed_files"), list):
        raise WorkspaceError("manifest managed_files must be a list")
    return value


def selected_copies(mode: str):
    return tuple(item for item in COPIES if mode in item[2])


def ignore_block() -> str:
    return "\n".join((IGNORE_BEGIN, *PRIVATE_IGNORES, IGNORE_END)) + "\n"


def private_ignore_content(target: Path) -> bytes:
    path = target / ".gitignore"
    try:
        existing = path.read_text(encoding="utf-8") if path.exists() else ""
    except UnicodeDecodeError as error:
        raise WorkspaceError("target .gitignore is not UTF-8") from error
    if IGNORE_BEGIN in existing or IGNORE_END in existing:
        if IGNORE_BEGIN not in existing or IGNORE_END not in existing:
            raise WorkspaceError("incomplete Zone-Harness-Grid block in target .gitignore")
        before, rest = existing.split(IGNORE_BEGIN, 1)
        _, after = rest.split(IGNORE_END, 1)
        updated = before.rstrip("\n") + ("\n" if before else "") + ignore_block() + after.lstrip("\n")
    else:
        updated = existing
        if updated and not updated.endswith("\n"):
            updated += "\n"
        if updated:
            updated += "\n"
        updated += ignore_block()
    return updated.encode("utf-8")


def install_private_ignore(target: Path) -> None:
    atomic_write(target / ".gitignore", private_ignore_content(target))


def private_ignore_errors(target: Path) -> list[str]:
    path = target / ".gitignore"
    if not path.is_file():
        return ["missing target .gitignore private-material rules"]
    try:
        lines = {line.strip() for line in path.read_text(encoding="utf-8").splitlines()}
    except UnicodeDecodeError:
        return ["target .gitignore is not UTF-8"]
    missing = [entry for entry in PRIVATE_IGNORES if entry not in lines]
    return [f"missing private ignore rule: {entry}" for entry in missing]


def emit(args: argparse.Namespace, payload: object, text: str | None = None) -> None:
    if getattr(args, "json", False):
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif text is not None:
        print(text)


def render_source(source: Path, destination: str, mode: str) -> bytes:
    data = source.read_bytes()
    if destination == "WORKSPACE-MODE.md":
        text = data.decode("utf-8").replace("<native|adapter|minimal>", mode, 1)
        return text.encode("utf-8")
    return data


def template_records(mode: str) -> list[dict[str, str]]:
    records = []
    for source, destination, _ in selected_copies(mode):
        rendered = render_source(ROOT.joinpath(*source.split("/")), destination, mode)
        records.append({
            "path": destination,
            "source": source,
            "template_sha256": digest_bytes(rendered),
        })
    return records


def command_init(args: argparse.Namespace) -> int:
    target = ensure_target(args.target)
    workbench = target / ".workbench"
    records = template_records(args.mode)
    ignore_path = target / ".gitignore"
    if ignore_path.exists() and (link_or_reparse(ignore_path) or not ignore_path.is_file()):
        raise WorkspaceError("refusing to write linked or non-file target .gitignore")
    ignore_data = private_ignore_content(target)
    if workbench.exists() and (link_or_reparse(workbench) or not workbench.is_dir()):
        raise WorkspaceError("refusing to replace linked or non-directory .workbench")
    collisions = collision_entries(target, args.mode)
    if manifest_path(target).exists():
        collisions.append(MANIFEST_NAME)
    if collisions and not args.reset:
        raise ConflictError("refusing to overwrite managed files; init is fresh-only, use reset --confirm-reset to replace managed files")

    with workspace_lock(target, "init"):
        stage = Path(tempfile.mkdtemp(prefix=".zone-harness-grid-stage-", dir=target))
        backup = target / f".zone-harness-grid-backup-{os.getpid()}"
        old_ignore = ignore_path.read_bytes() if ignore_path.exists() else None
        installed = False
        try:
            if workbench.exists():
                shutil.copytree(workbench, stage, dirs_exist_ok=True)
            for record in records:
                source = ROOT.joinpath(*record["source"].split("/"))
                destination = stage.joinpath(*record["path"].split("/"))
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(render_source(source, record["path"], args.mode))
                record["installed_sha256"] = digest_file(destination)
            (stage / "evidence").mkdir(parents=True, exist_ok=True)
            manifest = {
                "schema": MANIFEST_SCHEMA,
                "framework": FRAMEWORK_NAME,
                "framework_version": VERSION,
                "mode": args.mode,
                "initialized_on": date.today().isoformat(),
                "managed_files": records,
                "private_ignore": list(PRIVATE_IGNORES),
            }
            atomic_write(stage / MANIFEST_NAME, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            if workbench.exists():
                os.replace(workbench, backup)
            os.replace(stage, workbench)
            installed = True
            atomic_write(ignore_path, ignore_data)
            shutil.rmtree(backup, ignore_errors=True)
        except Exception:
            rollback_error: OSError | None = None
            if installed and workbench.exists():
                failed = target / f".zone-harness-grid-failed-{os.getpid()}"
                try:
                    os.replace(workbench, failed)
                except OSError as error:
                    rollback_error = error
                if backup.exists():
                    try:
                        os.replace(backup, workbench)
                    except OSError as error:
                        rollback_error = rollback_error or error
                if failed.exists():
                    shutil.rmtree(failed, ignore_errors=True)
            elif backup.exists():
                try:
                    os.replace(backup, workbench)
                except OSError as error:
                    rollback_error = error
            try:
                if old_ignore is None:
                    ignore_path.unlink(missing_ok=True)
                else:
                    atomic_write(ignore_path, old_ignore)
            except OSError as error:
                rollback_error = rollback_error or error
            if rollback_error is not None:
                raise WorkspaceError(f"initialization failed and rollback was incomplete; inspect .zone-harness-grid-* artifacts ({rollback_error.strerror or rollback_error.__class__.__name__})") from rollback_error
            raise
        finally:
            shutil.rmtree(stage, ignore_errors=True)
            if backup.exists() and workbench.exists():
                shutil.rmtree(backup, ignore_errors=True)
    emit(args, {"status": "initialized", "mode": args.mode}, f"Initialized {args.mode} workspace")
    return EXIT_OK


def command_reset(args: argparse.Namespace) -> int:
    if not args.confirm_reset:
        raise ConflictError("reset requires --confirm-reset; managed customizations will be replaced while unmanaged files are preserved")
    args.reset = True
    return command_init(args)


def command_adopt(args: argparse.Namespace) -> int:
    target = ensure_target(args.target)
    workbench = target / ".workbench"
    path = manifest_path(target)
    if path.exists():
        raise ConflictError("refusing to replace existing manifest")
    legacy = legacy_detection(target)
    if not legacy["detected"]:
        raise ValueError("no manifest-less legacy Zone-Harness-Grid workspace detected")
    if link_or_reparse(workbench):
        raise ValueError(f"refusing to adopt linked workspace: {workbench}")
    records: list[dict[str, object]] = []
    for source, destination, modes in COPIES:
        existing = workbench.joinpath(*destination.split("/"))
        if not existing.exists():
            continue
        if link_or_reparse(existing) or not existing.is_file():
            raise ValueError(f"refusing to adopt linked or non-file managed path: {existing}")
        try:
            existing.read_text(encoding="utf-8")
        except UnicodeDecodeError as error:
            raise ValueError(f"refusing to adopt non-UTF-8 managed file: {existing}") from error
        records.append({
            "path": destination,
            "source": source,
            "baseline_status": "unknown",
            "adopted_sha256": digest_file(existing),
        })
    if not records:
        raise ValueError("legacy workspace contains no recognized managed files")
    manifest = {
        "schema": MANIFEST_SCHEMA,
        "framework": "Zone-Harness-Grid",
        "framework_version": "UNKNOWN",
        "mode": args.mode,
        "adopted_on": date.today().isoformat(),
        "adoption": "legacy-manifest-bootstrap",
        "managed_files": records,
        "private_ignore": list(PRIVATE_IGNORES),
    }
    with workspace_lock(target, "adopt"):
        if path.exists():
            raise ConflictError("refusing to replace existing manifest")
        atomic_write(path, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
    emit(args, {"status": "adopted", "mode": args.mode, "baseline": "unknown"}, "Adopted legacy workspace manifest; existing files and .gitignore were not changed; template baselines remain unknown.")
    return EXIT_OK


def markdown_link_errors(workbench: Path, relative: str, text: str) -> list[str]:
    errors = []
    for raw in re.findall(r"(?<!!)\[[^\]]*\]\(([^)]+)\)", text):
        cleaned = raw.strip().strip("<>")
        parsed = urlsplit(cleaned)
        target = unquote(urlunsplit(("", "", parsed.path, parsed.query, "")))
        if not target or parsed.scheme or parsed.netloc or cleaned.startswith("mailto:"):
            continue
        pure = PurePosixPath(target)
        if pure.is_absolute() or ".." in pure.parts:
            errors.append(f"escaping Markdown link in {relative}: {raw}")
            continue
        resolved = workbench.joinpath(*PurePosixPath(relative).parent.parts, *pure.parts)
        if not resolved.exists():
            errors.append(f"broken Markdown link in {relative}: {raw}")
    return errors


def manifest_record_errors(records: list[object], allow_retired: bool = False) -> tuple[list[str], dict[str, dict]]:
    errors: list[str] = []
    by_path: dict[str, dict] = {}
    folded_paths: set[str] = set()
    sources: set[str] = set()
    known_sources = {item[0] for item in COPIES}
    expected_sources = {destination: source for source, destination, _ in COPIES}
    digest_re = re.compile(r"[0-9a-f]{64}")
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            errors.append(f"manifest managed_files entry {index} must be an object")
            continue
        relative = record.get("path")
        source = record.get("source")
        if not isinstance(relative, str) or not relative or PurePosixPath(relative).is_absolute() or ".." in PurePosixPath(relative).parts or "\\" in relative:
            errors.append(f"unsafe managed path in manifest: {relative!r}")
            continue
        folded = relative.casefold()
        if folded in folded_paths:
            errors.append(f"duplicate managed path or case conflict in manifest: {relative}")
            continue
        folded_paths.add(folded)
        if not isinstance(source, str) or (source not in known_sources and not allow_retired):
            errors.append(f"unknown template source for {relative}")
        elif source in known_sources and expected_sources.get(relative) != source and not allow_retired:
            errors.append(f"template source/path binding mismatch for {relative}")
        elif source in sources:
            errors.append(f"duplicate template source in manifest: {source}")
        else:
            sources.add(source)
        unknown = record.get("baseline_status") == "unknown"
        if unknown:
            digest = record.get("adopted_sha256")
            if not isinstance(digest, str) or not digest_re.fullmatch(digest):
                errors.append(f"invalid adopted digest for {relative}")
        else:
            for field in ("template_sha256", "installed_sha256"):
                digest = record.get(field)
                if not isinstance(digest, str) or not digest_re.fullmatch(digest):
                    errors.append(f"invalid {field} for {relative}")
        by_path[relative] = record
    return errors, by_path


def placeholder_errors(relative: str, text: str) -> list[str]:
    placeholders = sorted(set(PLACEHOLDER_RE.findall(text)))
    return [f"unresolved placeholder in {relative}: {placeholder}" for placeholder in placeholders]


def field_value(text: str, field: str) -> str | None:
    match = re.search(rf"(?m)^- {re.escape(field)}:\s*`?([^`\r\n]+?)`?\s*$", text)
    return match.group(1).strip() if match else None


def static_semantic_errors(workbench: Path, texts: dict[str, str], mode: str) -> list[str]:
    errors: list[str] = []
    for relative, text in texts.items():
        errors.extend(placeholder_errors(relative, text))

    task = texts.get("tasks/TASK-CARD.md")
    handoff = texts.get("tasks/HANDOFF.md")
    acceptance = texts.get("acceptance/ACCEPTANCE.md")
    if task and handoff:
        for field in ("work_item_id", "external_task_ref", "attempt_id"):
            left, right = field_value(task, field), field_value(handoff, field)
            if left and right and left != right:
                errors.append(f"handoff {field} does not match task card")
    if task and acceptance:
        for field in ("work_item_id", "attempt_id"):
            left, right = field_value(task, field), field_value(acceptance, field)
            if left and right and left != right:
                errors.append(f"acceptance {field} does not match task card")
    if acceptance:
        freshness = field_value(acceptance, "freshness")
        if freshness and freshness not in STATUS_VALUES:
            errors.append(f"invalid acceptance freshness: {freshness}")
        for heading in ("声明范围", "验证范围", "排除范围"):
            if not re.search(rf"(?m)^- \*\*{heading}\*\*：\s*\S+", acceptance):
                errors.append(f"acceptance scope is empty: {heading}")
    index = texts.get("memory/INDEX.md")
    if index:
        for line in index.splitlines():
            match = re.match(r"^\|\s*([^|]+?)\s*\|\s*`([^`]+)`\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|$", line)
            if not match or match.group(1).strip() in {"项目/主题", "---"}:
                continue
            page, status = match.group(2), match.group(4).strip().strip("`")
            page_path = workbench / "memory" / page
            if PurePosixPath(page).is_absolute() or ".." in PurePosixPath(page).parts or not page_path.is_file() or link_or_reparse(page_path):
                errors.append(f"memory index page missing or unsafe: {page}")
            if status not in STATUS_VALUES:
                errors.append(f"invalid memory index status for {page}: {status}")
    mode_text = texts.get("WORKSPACE-MODE.md", "")
    selected = field_value(mode_text, "选定模式")
    if selected and selected != mode:
        errors.append(f"workspace mode mapping says {selected}, manifest says {mode}")
    return errors


def verify_workspace(target: Path) -> list[str]:
    errors: list[str] = []
    incomplete = incomplete_entries(target)
    if incomplete:
        errors.append("incomplete workspace transaction artifacts: " + ", ".join(incomplete))
    try:
        manifest = load_manifest(target)
    except ValueError as error:
        return [str(error)]
    workbench = target / ".workbench"
    records = manifest.get("managed_files")
    if not isinstance(records, list):
        return ["manifest managed_files must be a list"]
    record_errors, by_path = manifest_record_errors(records)
    errors.extend(record_errors)
    adoption = manifest.get("adoption") == "legacy-manifest-bootstrap"
    required = tuple(by_path) if adoption else REQUIRED_BY_MODE[manifest["mode"]]
    for relative in required:
        if relative not in by_path:
            errors.append(f"manifest missing required file: {relative}")
    texts: dict[str, str] = {}
    for relative, record in sorted(by_path.items()):
        path = workbench.joinpath(*relative.split("/"))
        if link_or_reparse(path) or not path.is_file():
            errors.append(f"missing or linked managed file: {relative}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"managed file is not UTF-8: {relative}")
            continue
        texts[relative] = text
        source = record.get("source")
        template_digest = record.get("template_sha256")
        if not isinstance(source, str) or source not in {item[0] for item in COPIES}:
            errors.append(f"unknown template source for {relative}")
        elif record.get("baseline_status") == "unknown":
            pass
        else:
            candidate = ROOT.joinpath(*source.split("/"))
            if digest_bytes(render_source(candidate, relative, manifest["mode"])) != template_digest:
                errors.append(f"template summary is stale for {relative}")
        if path.suffix.lower() == ".md":
            errors.extend(markdown_link_errors(workbench, relative, text))
        if any(pattern.search(text) for pattern in SENSITIVE_PATTERNS):
            errors.append(f"sensitive material pattern in {relative}")
    if not adoption:
        customized = {
            relative: text for relative, text in texts.items()
            if digest_file(workbench.joinpath(*relative.split("/"))) != by_path[relative].get("installed_sha256")
        }
        related = ("tasks/TASK-CARD.md", "tasks/HANDOFF.md", "acceptance/ACCEPTANCE.md", "memory/INDEX.md", "WORKSPACE-MODE.md")
        semantic_context = dict(customized)
        if any(item in customized for item in related):
            semantic_context.update({item: texts[item] for item in related if item in texts})
        errors.extend(static_semantic_errors(workbench, semantic_context, manifest["mode"]))
        errors.extend(private_ignore_errors(target))
    return errors


def command_verify(args: argparse.Namespace) -> int:
    target = ensure_target(args.target)
    errors = verify_workspace(target)
    if errors:
        emit(args, {"status": "fail", "errors": errors}, "FAIL\n" + "\n".join(f"- {error}" for error in errors))
        return EXIT_VERIFY
    manifest = load_manifest(target)
    qualifier = "adopted legacy " if manifest.get("adoption") == "legacy-manifest-bootstrap" else ""
    emit(args, {"status": "pass", "mode": manifest["mode"], "adoption": manifest.get("adoption")}, f"PASS: {qualifier}{manifest['mode']} workspace verified")
    return EXIT_OK


def command_inspect(args: argparse.Namespace) -> int:
    target = ensure_target(args.target)
    path = manifest_path(target)
    result: dict[str, object] = {
        "target": ".",
        "git": git_facts(target),
        "governance_entries": governance_entries(target),
        "workbench": (target / ".workbench").is_dir(),
        "manifest": path.is_file(),
        "legacy": legacy_detection(target),
        "collisions": {mode: collision_entries(target, mode) for mode in MODES},
        "reparse_points": reparse_entries(target),
        "incomplete_transactions": incomplete_entries(target),
    }
    if path.is_file():
        try:
            manifest = load_manifest(target)
            result.update({"mode": manifest["mode"], "framework_version": manifest.get("framework_version"), "adoption": manifest.get("adoption"), "managed_files": len(manifest.get("managed_files", [])), "verification_errors": verify_workspace(target)})
        except ValueError as error:
            result["manifest_error"] = str(error)
    emit(args, result, json.dumps(result, ensure_ascii=False, indent=2))
    return EXIT_OK


def build_upgrade_plan(target: Path, requested_mode: str | None = None) -> dict[str, object]:
    manifest = load_manifest(target)
    installed_mode = manifest["mode"]
    target_mode = requested_mode or installed_mode
    if MODE_RANK[target_mode] < MODE_RANK[installed_mode]:
        raise ConflictError("mode downgrade requires manual review; no managed file will be silently deleted")
    record_errors, by_path = manifest_record_errors(manifest["managed_files"], allow_retired=True)
    if record_errors:
        raise WorkspaceError("invalid manifest: " + "; ".join(record_errors))
    workbench = target / ".workbench"
    candidate_records = {record["path"]: record for record in template_records(target_mode)}
    entries: list[dict[str, str]] = []
    all_paths = sorted(set(by_path) | set(candidate_records), key=str.casefold)
    for relative in all_paths:
        record = by_path.get(relative)
        candidate_record = candidate_records.get(relative)
        path = workbench.joinpath(*relative.split("/"))
        if record is None:
            classification = "add" if not path.exists() else "review-unmanaged"
        elif candidate_record is None:
            classification = "retire-preserve"
        elif not path.is_file() or link_or_reparse(path):
            classification = "missing"
        elif record.get("baseline_status") == "unknown":
            classification = "review"
        else:
            baseline = record.get("installed_sha256")
            current = digest_file(path)
            local_changed = current != baseline
            candidate_changed = candidate_record["template_sha256"] != record.get("template_sha256")
            if not local_changed and not candidate_changed:
                classification = "keep"
            elif not local_changed and candidate_changed:
                classification = "update"
            elif local_changed and not candidate_changed:
                classification = "preserve-local"
            else:
                classification = "review"
        entries.append({"class": classification, "path": relative})
    totals = {name: sum(item["class"] == name for item in entries) for name in sorted({item["class"] for item in entries})}
    return {
        "status": "plan",
        "read_only": True,
        "installed_version": manifest.get("framework_version", "UNKNOWN"),
        "candidate_version": VERSION,
        "installed_mode": installed_mode,
        "target_mode": target_mode,
        "entries": entries,
        "totals": totals,
    }


def command_upgrade_plan(args: argparse.Namespace) -> int:
    target = ensure_target(args.target)
    plan = build_upgrade_plan(target, args.mode)
    lines = [f"Upgrade plan: installed {plan['installed_version']} -> candidate {VERSION}; mode={plan['installed_mode']}->{plan['target_mode']}", "CLASS\tPATH"]
    lines.extend(f"{item['class']}\t{item['path']}" for item in plan["entries"])
    lines.append("Summary: " + ", ".join(f"{key}={value}" for key, value in plan["totals"].items()))
    lines.append("Read-only: no files were changed.")
    emit(args, plan, "\n".join(lines))
    return EXIT_OK


def apply_mode_transition(target: Path, target_mode: str) -> dict[str, object]:
    manifest = load_manifest(target)
    installed_mode = manifest["mode"]
    if MODE_RANK[target_mode] <= MODE_RANK[installed_mode]:
        raise ConflictError("mode apply only permits explicit expansion; downgrade or same-mode reset is not allowed")
    plan = build_upgrade_plan(target, target_mode)
    unsafe = [item for item in plan["entries"] if item["class"] not in {"keep", "add"}]
    if unsafe:
        raise ConflictError("mode apply requires a clean additive plan; resolve local, missing, retired, or unmanaged conflicts first")
    workbench = target / ".workbench"
    with workspace_lock(target, "mode-apply"):
        stage = Path(tempfile.mkdtemp(prefix=".zone-harness-grid-stage-", dir=target))
        backup = target / f".zone-harness-grid-backup-{os.getpid()}"
        installed = False
        try:
            shutil.copytree(workbench, stage, dirs_exist_ok=True)
            records = template_records(target_mode)
            old_records = {record["path"]: record for record in manifest["managed_files"]}
            for record in records:
                destination = stage.joinpath(*record["path"].split("/"))
                if record["path"] in old_records:
                    record = {**record, "installed_sha256": old_records[record["path"]].get("installed_sha256", digest_file(destination))}
                else:
                    source = ROOT.joinpath(*record["source"].split("/"))
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(render_source(source, record["path"], target_mode))
                    record["installed_sha256"] = digest_file(destination)
                if record["path"] == "WORKSPACE-MODE.md":
                    source = ROOT.joinpath(*record["source"].split("/"))
                    destination.write_bytes(render_source(source, record["path"], target_mode))
                    record["template_sha256"] = digest_file(destination)
                    record["installed_sha256"] = digest_file(destination)
                old_records[record["path"]] = record
            manifest["mode"] = target_mode
            manifest["framework_version"] = VERSION
            manifest["managed_files"] = [old_records[record["path"]] for record in records]
            manifest["mode_transition_on"] = date.today().isoformat()
            atomic_write(stage / MANIFEST_NAME, (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))
            os.replace(workbench, backup)
            os.replace(stage, workbench)
            installed = True
            shutil.rmtree(backup, ignore_errors=True)
        except Exception:
            if installed and workbench.exists():
                failed = target / f".zone-harness-grid-failed-{os.getpid()}"
                os.replace(workbench, failed)
                os.replace(backup, workbench)
                shutil.rmtree(failed, ignore_errors=True)
            elif backup.exists():
                os.replace(backup, workbench)
            raise
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    return {"status": "mode-applied", "from_mode": installed_mode, "mode": target_mode}


def command_mode_apply(args: argparse.Namespace) -> int:
    if not args.confirm_apply:
        raise ConflictError("mode apply requires --confirm-apply")
    target = ensure_target(args.target)
    result = apply_mode_transition(target, args.mode)
    emit(args, result, f"Applied additive mode transition {result['from_mode']} -> {result['mode']}")
    return EXIT_OK


def parser() -> argparse.ArgumentParser:
    value = argparse.ArgumentParser(description=__doc__)
    subparsers = value.add_subparsers(dest="command", required=True)
    for name, handler in (("inspect", command_inspect), ("verify", command_verify), ("upgrade-plan", command_upgrade_plan)):
        command = subparsers.add_parser(name)
        command.add_argument("target")
        command.add_argument("--json", action="store_true", help="emit one JSON document on stdout")
        if name == "upgrade-plan":
            command.add_argument("--mode", choices=MODES, help="plan an explicit mode expansion")
        command.set_defaults(handler=handler)
    adopt = subparsers.add_parser("adopt", aliases=["bootstrap"])
    adopt.add_argument("target")
    adopt.add_argument("--mode", choices=MODES, default="native")
    adopt.add_argument("--json", action="store_true", help="emit one JSON document on stdout")
    adopt.set_defaults(handler=command_adopt)
    init = subparsers.add_parser("init")
    init.add_argument("target")
    init.add_argument("--mode", choices=MODES, default="native")
    init.add_argument("--json", action="store_true", help="emit one JSON document on stdout")
    init.set_defaults(handler=command_init, reset=False)
    reset = subparsers.add_parser("reset")
    reset.add_argument("target")
    reset.add_argument("--mode", choices=MODES, required=True)
    reset.add_argument("--confirm-reset", action="store_true")
    reset.add_argument("--json", action="store_true", help="emit one JSON document on stdout")
    reset.set_defaults(handler=command_reset, reset=True)
    mode_apply = subparsers.add_parser("mode-apply")
    mode_apply.add_argument("target")
    mode_apply.add_argument("--mode", choices=MODES, required=True)
    mode_apply.add_argument("--confirm-apply", action="store_true")
    mode_apply.add_argument("--json", action="store_true", help="emit one JSON document on stdout")
    mode_apply.set_defaults(handler=command_mode_apply)
    return value


def main() -> int:
    args = parser().parse_args()
    try:
        return args.handler(args)
    except WorkspaceError as error:
        payload = {"status": "error", "code": error.exit_code, "error": str(error)}
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(f"ERROR: {error}", file=sys.stderr)
        return error.exit_code
    except OSError as error:
        message = error.strerror or error.__class__.__name__
        payload = {"status": "error", "code": EXIT_INVALID, "error": message}
        if getattr(args, "json", False):
            print(json.dumps(payload, ensure_ascii=False))
        else:
            print(f"ERROR: {message}", file=sys.stderr)
        return EXIT_INVALID


if __name__ == "__main__":
    sys.exit(main())
