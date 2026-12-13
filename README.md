# Zone-Harness-Grid

**Zone-Harness-Grid** is a portable workspace bootstrap and governance layer for collaboration between people and AI agents. It places project policy, planning, task boundaries, contract references, acceptance evidence, memory, and runtime facts under `.workbench/`, helping teams restore an editable and reviewable collaboration context on a new project, device, or session.

It does not take over application source code and is not tied to a specific agent, editor, model provider, or deployment platform.

## Core Principles

### The Workspace Environment Comes First

When constraints conflict, the higher-priority source wins in this order:

1. The current system, execution environment, and actual workspace boundaries;
2. Explicit authorization from the project owner and project-level rules;
3. The active task, plan, and acceptance requirements in `.workbench/`;
4. User preferences and historical memory;
5. Template defaults.

The framework may narrow an operating boundary, but it must never expand permissions, weaken host security controls, or present static configuration as runtime truth.

### Evidence Before Claims

- Work that was not executed is `NOT-RUN`, not passed.
- Insufficient or conflicting information is `UNKNOWN`, not guessed.
- A worker's completion statement is not independent acceptance.
- Passing an offline check does not imply that integration, GUI, device, deployment, or production validation passed.

### No Second Source of Truth

`.workbench` stores concise contract summaries and references. OpenAPI specifications, protobuf definitions, GraphQL schemas, database schemas, type definitions, and application implementations remain in their existing project-owned locations.

## What It Provides

After initialization, the target project receives:

```text
project/
└── .workbench/
    ├── START-HERE.md
    ├── POLICY.md
    ├── AGENTS.md
    ├── plans/
    │   └── PROJECT-PLAN.md
    ├── tasks/
    │   └── TASK-CARD.md
    ├── acceptance/
    │   └── ACCEPTANCE.md
    ├── memory/
    │   ├── MEMORY.md
    │   ├── INDEX.md
    │   ├── LOG.md
    │   └── projects/
    ├── evidence/
    └── runtime/
        └── RUNTIME-TRUTH.md
```

The included templates cover:

- Project briefs, goals, and non-goals;
- End-to-end vertical slices;
- Producer/consumer contract references;
- Worker handoff requirements;
- Integration matrices;
- Security gates selected by project applicability;
- Delivery closure and rollback information;
- Hot and cold memory plus an append-only work log;
- Runtime evidence for the actual models, tools, and permissions in use.

## Start in Five Minutes

### 1. Download and Verify the Release

Download the current ZIP from Releases and obtain the publisher-provided `SHA256SUMS.txt` through an independent trusted channel.

Windows PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 .\zone-harness-grid-1.0.2.zip
```

Linux or macOS:

```sh
sha256sum -c SHA256SUMS.txt
```

A checksum downloaded from the same location as the ZIP proves consistency only. By itself, it does not prove publisher identity.

### 2. Verify the Extracted Framework

```console
python -I scripts/verify-framework.py
```

The expected exit code is `0`. The verifier checks:

- The exact release payload manifest;
- UTF-8 text and per-file size limits;
- Symlinks and Windows reparse points;
- Relative Markdown links and anchors;
- Version format and model-routing placeholders;
- Cache files, absolute user paths, and high-confidence secret patterns.

### 3. Initialize the Workspace Layer

Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/init-workspace.ps1 -Target <TARGET_PROJECT_DIRECTORY>
```

Linux or macOS:

```sh
sh scripts/init-workspace.sh <TARGET_PROJECT_DIRECTORY>
```

Initialization refuses to overwrite existing managed files by default. Use the following options only after reviewing the differences and explicitly deciding to replace the managed workspace files:

```powershell
-Force
```

or:

```sh
--force
```

The initializer does not determine Git dirty state, project ownership, or action authorization for you.

### 4. Record Runtime Truth and Plan the Work

1. Open `.workbench/START-HERE.md` in the target project.
2. Complete `runtime/RUNTIME-TRUTH.md`.
3. For a complete project, fill in `plans/PROJECT-PLAN.md`.
4. For a local change, use `tasks/TASK-CARD.md` and record why full planning is exempted.
5. Record independent acceptance in `acceptance/ACCEPTANCE.md`.

## Development and Verification

Zone-Harness-Grid uses only the Python standard library, Windows PowerShell, and a POSIX shell.

Verify the framework:

```console
python -I scripts/verify-framework.py
```

Run security and initialization regression tests:

```console
python -I scripts/selftest.py
```

Build the deterministic release archive:

```console
python -I scripts/package.py
```

The packager runs verification first, writes only files listed in the explicit `scripts/payload.py` manifest, and produces a SHA-256 checksum file for the current release archive.

## Security Boundaries

Zone-Harness-Grid does not:

- Modify system settings, user profiles, or agent-platform configuration;
- Copy passwords, tokens, private keys, or real environment values;
- Restore project source code, dependencies, databases, or external services automatically;
- Commit, publish, deploy, or perform other high-impact actions automatically;
- Treat framework verification as production acceptance for a project;
- Upgrade or overwrite an existing `.workbench` automatically.

Report security issues through the repository's private GitHub Security Advisory channel whenever possible. Do not include credentials, private paths, or actionable exploit details in public issues.

## Documentation

The detailed governance documents currently use Simplified Chinese:

- [Quick start and recovery entry](START-HERE.md)
- [Work policy](POLICY.md)
- [Workspace layout](WORKSPACE-LAYOUT.md)
- [Model and execution routing](MODEL-ROUTING.md)
- [Memory protocol](MEMORY-PROTOCOL.md)
- [Security boundaries](SECURITY.md)
- [Migration checklist](MIGRATION-CHECKLIST.md)
- [Recovery drill](RECOVERY-DRILL.md)
- [Changelog](CHANGELOG.md)

## Current Maturity

The current release is suitable as:

- A workspace-governance bootstrap tool;
- A collaboration-context recovery layer for new devices and sessions;
- A set of permission, task-boundary, and handoff constraints for AI-assisted work;
- A project-planning and independent-acceptance template for small teams;
- A low-dependency, offline, cross-tool governance migration package.

It is not an application code generator, agent runtime, CI/CD platform, or production deployment system.

## License

This repository does not currently include an open-source license. Until a license is explicitly added, public visibility does not automatically grant permission to copy, modify, or redistribute the project.
