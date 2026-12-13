# Zone-Harness-Grid

**Zone-Harness-Grid** 是一套面向人类与 AI Agent 协作的便携式工作区冷启动规范层。它把项目政策、规划、任务边界、契约引用、验收、记忆与运行时事实放进项目的 `.workbench/`，帮助团队在新项目、新设备或新会话中快速恢复可编辑、可审查的协作上下文。

它不接管项目源码，也不绑定特定 Agent、编辑器、模型供应商或部署平台。

## 核心原则

### 工作区环境优先

约束冲突时，按以下顺序服从更高层规则：

1. 当前系统、调用环境和工作区实际边界；
2. 项目 Owner 的明确授权与项目规则；
3. `.workbench/` 中当前任务、计划和验收约定；
4. 用户偏好与历史记忆；
5. 模板默认值。

框架只能收窄操作边界，不能扩大权限、降低宿主安全限制，或把静态配置冒充运行时事实。

### 证据优先

- 未执行写 `NOT-RUN`，不能解释为通过；
- 信息不足写 `UNKNOWN`，不猜测；
- worker 的完成声明不等于独立验收；
- 离线检查通过不等于集成、GUI、真机、部署或生产通过。

### 不建立第二事实源

`.workbench` 只记录契约摘要和事实源引用。真实 OpenAPI、protobuf、GraphQL、数据库 schema、类型定义及业务实现继续保留在项目原有位置。

## 它提供什么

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

## 5 分钟开始

### 1. 获取并校验发布包

从 Release 下载当前 ZIP，并从独立可信渠道取得发布者提供的 `SHA256SUMS.txt`。

Windows PowerShell：

```powershell
Get-FileHash -Algorithm SHA256 .\zone-harness-grid-1.0.2.zip
```

Linux / macOS：

```sh
sha256sum -c SHA256SUMS.txt
```

与 ZIP 同一下载位置的摘要只能证明传输一致性，不能单独证明发布者身份。

### 2. 解压后验证框架

```console
python -I scripts/verify-framework.py
```

预期退出码为 `0`。验证器检查：

- 精确发布载荷清单；
- UTF-8 和单文件大小；
- symlink / reparse point；
- Markdown 相对链接与锚点；
- 版本格式与路由占位符；
- 缓存、绝对用户路径和高置信敏感信息模式。

### 3. 初始化项目规范层

Windows PowerShell：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/init-workspace.ps1 -Target <目标项目目录>
```

Linux / macOS：

```sh
sh scripts/init-workspace.sh <目标项目目录>
```

初始化默认拒绝覆盖已有受管文件。只有审阅差异并明确决定替换时，才使用：

```powershell
-Force
```

或：

```sh
--force
```

初始化脚本不会替你判断 Git dirty、项目 Owner 或动作授权。

### 4. 填写运行时事实和计划

1. 打开目标项目的 `.workbench/START-HERE.md`；
2. 填写 `runtime/RUNTIME-TRUTH.md`；
3. 完整项目填写 `plans/PROJECT-PLAN.md`；
4. 局部修复填写 `tasks/TASK-CARD.md` 并记录规划豁免理由；
5. 将独立验收结果写入 `acceptance/ACCEPTANCE.md`。

## 开发与验证

本项目只依赖 Python 标准库、Windows PowerShell 或 POSIX shell。

框架验证：

```console
python -I scripts/verify-framework.py
```

安全和初始化回归：

```console
python -I scripts/selftest.py
```

构建确定性发布包：

```console
python -I scripts/package.py
```

打包器会先运行验证，只按 `scripts/payload.py` 的显式白名单写入 ZIP，并生成当前发布包的 SHA-256 清单。

## 安全边界

Zone-Harness-Grid 不会：

- 修改系统设置、用户 profile 或 Agent 平台配置；
- 复制密码、令牌、私钥或真实环境值；
- 自动恢复项目源码、依赖、数据库或外部服务；
- 自动提交、发布、部署或执行高影响操作；
- 把框架自检结果当成项目生产验收；
- 自动升级或覆盖已有 `.workbench`。

安全问题请优先使用 GitHub 仓库的私密 Security Advisory 报告，不要在公开 Issue 中附带凭据、私有路径或可利用细节。

## 文档索引

- [快速入口](START-HERE.md)
- [工作政策](POLICY.md)
- [工作空间布局](WORKSPACE-LAYOUT.md)
- [模型与执行路由](MODEL-ROUTING.md)
- [记忆协议](MEMORY-PROTOCOL.md)
- [安全边界](SECURITY.md)
- [迁移检查清单](MIGRATION-CHECKLIST.md)
- [恢复演练](RECOVERY-DRILL.md)
- [版本记录](CHANGELOG.md)

## 当前成熟度

当前版本适合作为：

- 工作区规范冷启动工具；
- 新设备或新会话的协作上下文恢复层；
- AI Agent 开工前的权限、任务和 handoff 约束；
- 小团队项目规划与独立验收模板；
- 低依赖、离线、跨工具的规范迁移包。

它不是业务代码脚手架、Agent 运行时、CI/CD 平台或生产部署系统。

## License

当前仓库尚未附带开源许可证。在许可证明确之前，仓库公开可见不代表自动授予复制、修改或再分发权利。
