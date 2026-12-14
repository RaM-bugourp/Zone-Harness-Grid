# Changelog

## 1.1.0

- 新增 Native、Adapter、Minimal 三种接入模式及模式映射模板。
- 将任务卡升级为 task envelope，明确区分稳定 `work_item_id`、外部 `external_task_ref` 与单次 `attempt_id`。
- 新增独立 `HANDOFF.md`，并纳入初始化和发布载荷。
- 验收模板增加声明范围、验证范围、排除范围及证据 freshness 分层。
- 明确记忆晋升门槛与 INDEX 的单页路由、过期降级规则。
- 新增仅依赖标准库的 `scripts/workspace.py`：`inspect` 只读输出 Git top-level、branch/HEAD/remotes、治理入口、碰撞、reparse point 与 legacy 检测；`init` 写 manifest；`verify` 验证工作区；`upgrade-plan` 提供只读三方升级分类。
- 新增显式 `adopt` / `bootstrap`，可为无 manifest 的 1.0.x 工作区只新增 manifest；不覆盖现有文件，旧模板基线未知并在升级计划中保守归为 `review`。
- selftest 增加目标必须存在、inspect/upgrade-plan 只读、manifest、模式隔离、private ignore 与模板漂移回归。
- 修正文档与自测中的载荷数量漂移：数量统一从显式 payload 计算，不再维护 28/29 手写证据。

## 1.0.2

- 项目正式命名为 Zone-Harness-Grid，并提供面向 GitHub 仓库的 README 与发布说明。
- 明确当前系统、调用环境与工作区边界具有最高优先级，框架不得扩大权限或覆盖宿主约束。
- 将项目简报、垂直切片、契约引用、联调矩阵、安全门禁和交付收口映射到现有计划、任务与验收模板，不新增第二套事实源。
- 增强 Agent 路由依据与 worker handoff，继续以运行时证据而非模型名称判断能力。
- 收紧敏感扫描盲区、载荷 symlink/reparse point、初始化写入路径和 VERSION 格式，并扩充隔离负例与初始化回归。
- 允许在 Git 工作树中运行验证器，但 `.git/` 始终排除在发布载荷之外。

## 1.0.1

- 用显式载荷清单统一验证与确定性打包，拒绝未知、缓存、二进制和过大文件。
- 扩展路径、敏感凭据与 Markdown anchor 检查，并对本地证据单独执行敏感扫描。
- 新增 append-only 日志模板与安全回归自测，完善外部清单校验和恢复边界。

## 1.0.0

- 首个冷存储版本。
- 提供跨平台初始化、验证、确定性打包、治理模板与恢复演练。
- 明确证据、授权、记忆完整性、运行时真值和敏感信息边界。
