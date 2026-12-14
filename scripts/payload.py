#!/usr/bin/env python3
"""Single source of truth for the portable release payload."""
from __future__ import annotations

from pathlib import Path

MAX_PAYLOAD_BYTES = 1024 * 1024

# Keep this explicit. Adding a release file requires a reviewed manifest change.
PAYLOAD_FILES = (
    "README.md",
    "START-HERE.md",
    "POLICY.md",
    "WORKSPACE-LAYOUT.md",
    "WORKSPACE-MODES.md",
    "MODEL-ROUTING.md",
    "MEMORY-PROTOCOL.md",
    "SECURITY.md",
    "MIGRATION-CHECKLIST.md",
    "RECOVERY-DRILL.md",
    "CHANGELOG.md",
    "VERSION",
    "templates/AGENTS.md",
    "templates/WORKSPACE-MODE.md",
    "templates/PROJECT-PLAN.md",
    "templates/TASK-CARD.md",
    "templates/HANDOFF.md",
    "templates/ACCEPTANCE.md",
    "templates/MEMORY.md",
    "templates/MEMORY-INDEX.md",
    "templates/PROJECT-MEMORY.md",
    "templates/RUNTIME-TRUTH.md",
    "templates/LOG.md",
    "templates/ENV.example",
    "templates/GITIGNORE.snippet",
    "references/WORK-HISTORY-SUMMARY.md",
    "scripts/init-workspace.ps1",
    "scripts/init-workspace.sh",
    "scripts/workspace.py",
    "scripts/payload.py",
    "scripts/verify-framework.py",
    "scripts/package.py",
    "scripts/selftest.py",
)

LOCAL_NON_PAYLOAD_FILES = {".gitignore", "EVIDENCE.md"}


def payload_paths(root: Path):
    """Yield manifest entries in stable archive order."""
    for name in PAYLOAD_FILES:
        yield name, root.joinpath(*name.split("/"))


def allowed_local_file(relative: str) -> bool:
    """Return whether a non-payload file is an explicitly local/generated artifact."""
    if relative in LOCAL_NON_PAYLOAD_FILES or relative == "release/SHA256SUMS.txt":
        return True
    prefixes = ("release/zone-harness-grid-", "release/portable-workspace-framework-")
    return relative.endswith(".zip") and relative.startswith(prefixes)
