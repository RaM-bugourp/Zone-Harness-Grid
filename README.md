# Zone-Harness-Grid

[简体中文](#简体中文) · [English](#english)

---

## 简体中文

**Zone-Harness-Grid** 是一套面向人类与 AI Agent 协作的便携式工作区冷启动与治理规范层。它把项目政策、规划、任务边界、契约引用、验收证据、记忆与运行时事实放进项目的 `.workbench/`，帮助团队在新项目、新设备或新会话中快速恢复可编辑、可审查的协作上下文。

它不接管项目源码，也不绑定特定 Agent、编辑器、模型供应商或部署平台。

### 核心原则

#### 工作区环境优先

约束冲突时，按以下顺序服从更高层规则：

1. 当前系统、调用环境和工作区实际边界；
2. 项目 Owner 的明确授权与项目规则；
3. `.workbench/` 中当前任务、计划和验收约定；
4. 用户偏好与历史记忆；
5. 模板默认值。

框架只能收窄操作边界，不能扩大权限、降低宿主安全限制，或把静态配置冒充运行时事实。

#### 证据优先

- 未执行写 `NOT-RUN`，不能解释为通过；
- 信息不足或冲突写 `UNKNOWN`，不猜测；
- worker 的完成声明不等于独立验收；
- 离线检查通过不等于集成、GUI、真机、部署或生产通过。

#### 不建立第二事实源

`.workbench` 只记录契约摘要和事实源引用。真实 OpenAPI、protobuf、GraphQL、数据库 schema、类型定义及业务实现继续保留在项目原有位置。

### 它提供什么

初始化后，目标项目将获得：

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

现有模板覆盖：

- 项目简报与目标/非目标；
- 端到端垂直切片；
- producer / consumer 契约引用；
- worker handoff；
- 联调矩阵；
- 按适用性填写的安全门禁；
- 交付收口与回退；
- 热/冷记忆和 append-only 日志；
- 实际模型、工具和权限的运行时取证。

### 三种接入模式

- **Native**：完整使用 `.workbench` 计划、任务、handoff、验收和记忆结构；适合新项目。
- **Adapter**：保留项目既有 issue / ADR / 计划作为事实源，`.workbench` 只保存 ID、摘要和引用。
- **Minimal**：仅安装局部任务所需的任务信封、handoff、验收、运行时与安全入口；范围扩大时必须升级模式。

详见 [工作区模式](WORKSPACE-MODES.md)。

### Ram-AdminX 实际试用

我们已将 Zone-Harness-Grid `1.0.2` 接入一个已有独立治理体系的 Django + Vue 项目 Ram-AdminX，并用它承载了一次真实的账户安全修复。

这次试用验证了：

- `.workbench` 可以在不替换根级 `AGENTS.md` 或既有 Harness 的前提下作为便携索引层；
- 任务需要区分内部 `work_item_id`、外部任务引用和具体 attempt；
- 实现者测试、独立代码复核、独立测试复跑、人工签署和生产就绪必须分别记录；
- 历史证据存在不代表当前 attempt 已 fresh 验证；
- 已有治理体系的项目更适合 Adapter 思路，而不是复制第二份完整计划和契约。

实际修复统一了管理员创建用户、重置密码和 AI 创建审批的 Django 密码验证策略。隔离内存数据库下，32 个邻接测试和 66 个完整 RBAC 测试通过，独立只读代码复核通过；HTTP、浏览器、人工签署和生产仍明确为 `NOT-RUN`。

试用同时暴露出当前稳定版需要通过目标预检、安装 manifest、落地工作区验证、旧工作区安全 adoption、attempt 级 handoff、范围化验收和只读升级预览来改善。这些能力已在 1.1.0 候选中实现并经过本地循环验证，但本次提交仍不等于生产部署或项目验收。

### 五分钟开始

#### 1. 获取并校验发布包

从 Releases 下载当前 ZIP，并从独立可信渠道取得发布者提供的 `SHA256SUMS.txt`。

Windows PowerShell：

```powershell
Get-FileHash -Algorithm SHA256 .\zone-harness-grid-1.1.0.zip
```

Linux / macOS：

```sh
sha256sum -c SHA256SUMS.txt
```

与 ZIP 同一下载位置的摘要只能证明传输一致性，不能单独证明发布者身份。

#### 2. 解压后验证框架

```console
python -I scripts/verify-framework.py
```

预期退出码为 `0`。验证器检查：

- 精确发布载荷清单；
- UTF-8 和单文件大小；
- symlink / Windows reparse point；
- Markdown 相对链接与锚点；
- 版本格式与路由占位符；
- 缓存、绝对用户路径和高置信敏感信息模式。

#### 3. 初始化项目规范层

先确认目标目录已存在，再只读检查：

```console
python -I scripts/workspace.py inspect <目标项目目录>
```

新工作区：

```console
python -I scripts/workspace.py init <目标项目目录> --mode adapter
python -I scripts/workspace.py verify <目标项目目录>
```

无 manifest 的 1.0.x 旧工作区：

```console
python -I scripts/workspace.py adopt <目标项目目录> --mode adapter
python -I scripts/workspace.py verify <目标项目目录>
```

升级预览：

```console
python -I scripts/workspace.py upgrade-plan <目标项目目录> --mode native
```

只有计划所有条目均为 `keep` 或 `add` 时，才可显式应用纯增量模式扩展：

```console
python -I scripts/workspace.py mode-apply <目标项目目录> --mode native --confirm-apply
```

替换受管定制属于破坏性重置，不是升级：

```console
python -I scripts/workspace.py reset <目标项目目录> --mode native --confirm-reset
```

`reset` 会替换受管文件但保留 unmanaged 文件；执行前必须审阅 inspect 和 upgrade plan。初始化默认拒绝覆盖；失败时会尝试回滚，若回滚本身失败会保留诊断工件，不能视作绝对事务保证。`inspect` 与 `upgrade-plan` 只读，PowerShell 和 shell 包装脚本只调用 `init`。

各 workspace CLI 命令支持 `--json`：成功为 `0`、验证失败为 `1`、参数错误为 `2`、并发/覆盖/降级冲突为 `3`、无效目标或 I/O/manifest 错误为 `4`。JSON 模式在 stdout 输出一个文档，非 JSON 错误写 stderr。

#### 4. 填写运行时事实和计划

1. 打开目标项目的 `.workbench/START-HERE.md`；
2. 填写 `runtime/RUNTIME-TRUTH.md`；
3. 完整项目填写 `plans/PROJECT-PLAN.md`；
4. 局部修复填写 `tasks/TASK-CARD.md` 并记录规划豁免理由；
5. 将独立验收结果写入 `acceptance/ACCEPTANCE.md`。

### 开发与验证

本项目只依赖 Python 标准库、Windows PowerShell 或 POSIX shell。

```console
# 验证框架
python -I scripts/verify-framework.py

# 安全与初始化回归
python -I scripts/selftest.py

# 构建确定性发布包
python -I scripts/package.py
```

打包器会先运行验证，只按 `scripts/payload.py` 的显式白名单写入 ZIP，并生成当前发布包的 SHA-256 清单。

### 安全边界

Zone-Harness-Grid 不会：

- 修改系统设置、用户 profile 或 Agent 平台配置；
- 复制密码、令牌、私钥或真实环境值；
- 自动恢复项目源码、依赖、数据库或外部服务；
- 自动提交、发布、部署或执行高影响操作；
- 把框架自检结果当成项目生产验收；
- 自动升级或覆盖已有 `.workbench`。

安全问题请优先使用仓库的私密 GitHub Security Advisory 报告。不要在公开 Issue 中附带凭据、私有路径或可利用细节。

### 文档索引

- [快速入口](START-HERE.md)
- [工作政策](POLICY.md)
- [工作空间布局](WORKSPACE-LAYOUT.md)
- [Native / Adapter / Minimal 模式](WORKSPACE-MODES.md)
- [模型与执行路由](MODEL-ROUTING.md)
- [记忆协议](MEMORY-PROTOCOL.md)
- [安全边界](SECURITY.md)
- [迁移检查清单](MIGRATION-CHECKLIST.md)
- [恢复演练](RECOVERY-DRILL.md)
- [版本记录](CHANGELOG.md)

### 当前成熟度

当前版本适合作为：

- 工作区规范冷启动工具；
- 新设备或新会话的协作上下文恢复层；
- AI Agent 开工前的权限、任务和 handoff 约束；
- 小团队项目规划与独立验收模板；
- 低依赖、离线、跨工具的规范迁移包。

它不是业务代码脚手架、Agent 运行时、CI/CD 平台或生产部署系统。

### 许可证

当前仓库尚未附带开源许可证。在许可证明确之前，仓库公开可见不代表自动授予复制、修改或再分发权利。

[返回顶部](#zone-harness-grid)

---

## English

**Zone-Harness-Grid** is a portable workspace bootstrap and governance layer for collaboration between people and AI agents. It places project policy, planning, task boundaries, contract references, acceptance evidence, memory, and runtime facts under `.workbench/`, helping teams restore an editable and reviewable collaboration context on a new project, device, or session.

It does not take over application source code and is not tied to a specific agent, editor, model provider, or deployment platform.

### Core Principles

#### The Workspace Environment Comes First

When constraints conflict, the higher-priority source wins in this order:

1. The current system, execution environment, and actual workspace boundaries;
2. Explicit authorization from the project owner and project-level rules;
3. The active task, plan, and acceptance requirements in `.workbench/`;
4. User preferences and historical memory;
5. Template defaults.

The framework may narrow an operating boundary, but it must never expand permissions, weaken host security controls, or present static configuration as runtime truth.

#### Evidence Before Claims

- Work that was not executed is `NOT-RUN`, not passed.
- Insufficient or conflicting information is `UNKNOWN`, not guessed.
- A worker's completion statement is not independent acceptance.
- Passing an offline check does not imply that integration, GUI, device, deployment, or production validation passed.

#### No Second Source of Truth

`.workbench` stores concise contract summaries and references. OpenAPI specifications, protobuf definitions, GraphQL schemas, database schemas, type definitions, and application implementations remain in their existing project-owned locations.

### What It Provides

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

### Three Adoption Modes

- **Native** uses the complete `.workbench` planning, task, handoff, acceptance, and memory structure.
- **Adapter** keeps existing issues, ADRs, and plans as sources of truth while `.workbench` stores IDs, summaries, and references only.
- **Minimal** installs only the task envelope, handoff, acceptance, runtime, and security entry points for local low-risk work; expand the mode before expanding scope.

See [workspace modes](WORKSPACE-MODES.md).

### Ram-AdminX Field Trial

Zone-Harness-Grid `1.0.2` was applied to Ram-AdminX, an existing Django + Vue project with its own mature governance system, and used to carry a real account-security fix.

The trial confirmed that:

- `.workbench` can act as a portable index layer without replacing the root `AGENTS.md` or the project's existing Harness;
- Workflows need separate internal work-item IDs, external task references, and concrete attempts;
- Implementer-run tests, independent code review, independent test reruns, human sign-off, and production readiness must remain distinct states;
- Historical evidence may exist without being fresh evidence for the current attempt;
- Projects with existing governance need an Adapter approach rather than a duplicated plan and contract system.

The real fix aligned Django password validation across administrator user creation, password reset, and AI-assisted user-creation approval. Using an isolated in-memory database, 32 adjacent tests and 66 complete RBAC tests passed, followed by an independent read-only code review. HTTP, browser, human sign-off, and production validation remain explicitly `NOT-RUN`.

The trial identified target inspection, installation manifests, deployed-workspace verification, safe legacy adoption, attempt-level handoffs, scoped acceptance, and read-only upgrade planning as necessary improvements. These capabilities are implemented and locally validated in this `1.1.0` candidate; this repository push still does not constitute production deployment or project acceptance.

### Start in Five Minutes

#### 1. Download and Verify the Release

Download the current ZIP from Releases and obtain the publisher-provided `SHA256SUMS.txt` through an independent trusted channel.

Windows PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 .\zone-harness-grid-1.1.0.zip
```

Linux or macOS:

```sh
sha256sum -c SHA256SUMS.txt
```

A checksum downloaded from the same location as the ZIP proves consistency only. By itself, it does not prove publisher identity.

#### 2. Verify the Extracted Framework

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

#### 3. Initialize the Workspace Layer

First confirm that the target directory already exists, then inspect it without writing:

```console
python -I scripts/workspace.py inspect <TARGET_PROJECT_DIRECTORY>
```

For a new workspace:

```console
python -I scripts/workspace.py init <TARGET_PROJECT_DIRECTORY> --mode adapter
python -I scripts/workspace.py verify <TARGET_PROJECT_DIRECTORY>
```

For a manifest-less 1.0.x legacy workspace:

```console
python -I scripts/workspace.py adopt <TARGET_PROJECT_DIRECTORY> --mode adapter
python -I scripts/workspace.py verify <TARGET_PROJECT_DIRECTORY>
```

Preview an upgrade:

```console
python -I scripts/workspace.py upgrade-plan <TARGET_PROJECT_DIRECTORY> --mode native
```

Apply a mode expansion only when every plan entry is `keep` or `add`:

```console
python -I scripts/workspace.py mode-apply <TARGET_PROJECT_DIRECTORY> --mode native --confirm-apply
```

Replacing managed customizations is a destructive reset, not an upgrade:

```console
python -I scripts/workspace.py reset <TARGET_PROJECT_DIRECTORY> --mode native --confirm-reset
```

Reset replaces managed files but preserves unmanaged files; review inspect and upgrade-plan output first. Initialization refuses overwrite by default. It uses same-directory staging, atomic replacement, and a short-lived lock; rollback is attempted on failure, but an incomplete rollback retains diagnostic artifacts for manual recovery and is not an absolute transaction guarantee. `inspect` and `upgrade-plan` are read-only, and the PowerShell/shell wrappers call `init` only.

All workspace CLI commands support `--json`: exit codes are `0` for success, `1` for verification failure, `2` for CLI usage, `3` for conflict/lock/downgrade, and `4` for invalid target, manifest, or I/O. JSON mode emits one document on stdout; non-JSON errors use stderr.

#### 4. Record Runtime Truth and Plan the Work

1. Open `.workbench/START-HERE.md` in the target project.
2. Complete `runtime/RUNTIME-TRUTH.md`.
3. For a complete project, fill in `plans/PROJECT-PLAN.md`.
4. For a local change, use `tasks/TASK-CARD.md` and record why full planning is exempted.
5. Record independent acceptance in `acceptance/ACCEPTANCE.md`.

### Development and Verification

Zone-Harness-Grid uses only the Python standard library, Windows PowerShell, and a POSIX shell.

```console
# Verify the framework
python -I scripts/verify-framework.py

# Run security and initialization regression tests
python -I scripts/selftest.py

# Build the deterministic release archive
python -I scripts/package.py
```

The packager runs verification first, writes only files listed in the explicit `scripts/payload.py` manifest, and produces a SHA-256 checksum file for the current release archive.

### Security Boundaries

Zone-Harness-Grid does not:

- Modify system settings, user profiles, or agent-platform configuration;
- Copy passwords, tokens, private keys, or real environment values;
- Restore project source code, dependencies, databases, or external services automatically;
- Commit, publish, deploy, or perform other high-impact actions automatically;
- Treat framework verification as production acceptance for a project;
- Upgrade or overwrite an existing `.workbench` automatically.

Report security issues through the repository's private GitHub Security Advisory channel whenever possible. Do not include credentials, private paths, or actionable exploit details in public issues.

### Documentation

The detailed governance documents currently use Simplified Chinese:

- [Quick start and recovery entry](START-HERE.md)
- [Work policy](POLICY.md)
- [Workspace layout](WORKSPACE-LAYOUT.md)
- [Native / Adapter / Minimal modes](WORKSPACE-MODES.md)
- [Model and execution routing](MODEL-ROUTING.md)
- [Memory protocol](MEMORY-PROTOCOL.md)
- [Security boundaries](SECURITY.md)
- [Migration checklist](MIGRATION-CHECKLIST.md)
- [Recovery drill](RECOVERY-DRILL.md)
- [Changelog](CHANGELOG.md)

### Current Maturity

The current release is suitable as:

- A workspace-governance bootstrap tool;
- A collaboration-context recovery layer for new devices and sessions;
- A set of permission, task-boundary, and handoff constraints for AI-assisted work;
- A project-planning and independent-acceptance template for small teams;
- A low-dependency, offline, cross-tool governance migration package.

It is not an application code generator, agent runtime, CI/CD platform, or production deployment system.

### License

This repository does not currently include an open-source license. Until a license is explicitly added, public visibility does not automatically grant permission to copy, modify, or redistribute the project.

[Back to top](#zone-harness-grid)
