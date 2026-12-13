# Zone-Harness-Grid 1.0.2

这是一个不绑定特定代理、编辑器或平台的工作空间规范层。它把政策、规划、验收、记忆与运行时事实放进项目的 `.workbench/`，但不接管项目源码。

当前系统、调用环境和工作区的实际约束具有最高优先级。框架不能扩大权限、降低宿主限制或用静态模板替代运行时事实。

## 5 分钟恢复规范层

1. 解压本包，并在包根运行 `python scripts/verify-framework.py`。
2. 选定一个已有或全新的项目目录。
3. Windows PowerShell：`powershell -ExecutionPolicy Bypass -File scripts/init-workspace.ps1 -Target <目标目录>`。
4. Linux/macOS：`sh scripts/init-workspace.sh <目标目录>`。
5. 打开目标目录的 `.workbench/START-HERE.md`，填写 `RUNTIME-TRUTH.md`，再建立项目计划或局部任务卡。

这 5 分钟只恢复**可编辑的规范层**，不恢复项目源码、运行依赖、秘密、外部服务或生产状态。

在解压前，应从独立可信渠道取得发布者提供的 `SHA256SUMS.txt`（不要只信与 ZIP 同一下载位置的清单），然后校验：

- Windows PowerShell：`Get-FileHash -Algorithm SHA256 <PATH>`，将输出与外部清单逐字比较。
- Linux/macOS：`sha256sum -c <PATH>`（`<PATH>` 指向外部取得的清单；清单内 ZIP 文件名需与本地一致）。

初始化默认拒绝覆盖。只有在已审阅差异且明确希望替换规范文件时，才使用 `-Force` 或 `--force`。初始化脚本不会替你判断 Git dirty、项目 Owner 或动作授权；这些必须在执行前人工确认。

## Windows / Linux / macOS

- **Windows**：需要 Windows PowerShell 5.1 或更新版本，以及 Python 3。
- **Linux**：需要 POSIX shell；Python 3 仅用于验证和打包。
- **macOS**：使用系统 shell 调用方式 `sh scripts/init-workspace.sh`；Python 命令通常为 `python3`。
- 脚本只写用户指定的目标目录，不修改系统设置、用户 profile 或任何代理工具配置。

## 新设备检查清单

- [ ] 校验 ZIP 外部提供的 SHA-256 清单。
- [ ] 解压后运行框架验证，确认退出码 0。
- [ ] 确认目标目录与项目所有者。
- [ ] 检查目标目录已有文件和版本控制 dirty 状态。
- [ ] 确认运行权限、任务授权和审批状态是三件不同的事。
- [ ] 在 `RUNTIME-TRUTH.md` 记录本次实际工具、路由、日期和证据。
- [ ] 完整项目先规划；局部修复记录豁免理由和验证范围。
- [ ] 将秘密放在包外的安全存储，只在环境变量中引用。
- [ ] 执行正向、负向和回归验证，并保留命令与退出码。
- [ ] 发布、提交、安装或外部写入前重新确认授权。

## 方法映射

项目简报与垂直切片写入 `plans/PROJECT-PLAN.md`，任务边界与契约引用写入 `tasks/TASK-CARD.md`，联调、安全和交付收口写入 `acceptance/ACCEPTANCE.md`，实际 Agent 路由写入 `runtime/RUNTIME-TRUTH.md`。这些能力不要求安装或绑定任何 Harness；框架自检通过也不能替代具体项目的构建、集成、安全或生产验收。

真实 OpenAPI、protobuf、GraphQL、数据库 schema 或类型定义仍留在项目原有事实源中，`.workbench` 只保存摘要与引用。

## 可选 DSH 适配

若运行环境是 DSH，可把主协调、worker 执行、独立验收映射到其 agent 能力，并用新会话投影或运行时证据填写 `RUNTIME-TRUTH.md`。框架不要求 DSH，不修改 DSH profile，也不假设静态配置等于运行时事实。

继续阅读：[政策](POLICY.md)、[目录边界](WORKSPACE-LAYOUT.md)、[模型路由](MODEL-ROUTING.md)、[记忆协议](MEMORY-PROTOCOL.md)、[安全](SECURITY.md)。
