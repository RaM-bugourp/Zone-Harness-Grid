# 验收记录

- 验收人: `<REVIEWER>`
- 日期: `<YYYY-MM-DD>`
- 对象/版本: `<SUBJECT>`
- work_item_id: `<STABLE-WORK-ITEM-ID>`
- attempt_id: `<ATTEMPT-ID>`
- 总状态: `NOT-RUN`

## Scope 分层

- **声明范围**：本次结论精确覆盖的文件、行为、平台和版本。
- **验证范围**：实际执行的静态、单元、集成、GUI、真机、部署等层级。
- **排除范围**：明确未验证或不适用的边界；不得从较低层外推。

## Evidence freshness

- 证据产生时间: `<YYYY-MM-DDThh:mm:ssZ>`
- 证据对应版本 / 摘要: `<VERSION-OR-DIGEST>`
- freshness: `CURRENT | STALE | UNKNOWN`
- 失效条件: `<CODE/CONFIG/ENVIRONMENT CHANGE>`

> `CURRENT` 表示证据晚于被验对象最后相关变更，且版本、命令与环境可对应；否则写 `STALE` 或 `UNKNOWN`。历史证据可作背景，不可直接证明当前状态。

## 验证层级

| 层级 | 命令或步骤 | 预期 | 实际 | 证据 | freshness | 状态 |
|---|---|---|---|---|---|---|
| 静态 | `<COMMAND>` | 退出码 0 | `NOT-RUN` | `<EVIDENCE>` | `UNKNOWN` | `NOT-RUN` |

## 联调矩阵（适用时）

| 链路 / 接口 | Producer | Consumer | 环境 | 契约 / 数据版本 | Owner | 预期 | 实际 / 证据 | freshness | 状态 |
|---|---|---|---|---|---|---|---|---|---|
| `<FLOW>` | `<PRODUCER>` | `<CONSUMER>` | `<ENV>` | `<VERSION>` | `<OWNER>` | `<EXPECTED>` | `NOT-RUN` | `UNKNOWN` | `NOT-RUN` |

## 负例与回归

## 安全门禁（按项目适用性填写）

- 身份认证 / 越权负例：`N/A` 或证据
- 输入边界与 fail-closed：`N/A` 或证据
- secret / 敏感数据：`N/A` 或证据
- 依赖 / 制品：`N/A` 或证据
- 数据暴露与回退：`N/A` 或证据

## 变更范围抽查

## 交付收口

- 实际变更：
- 契约 / 迁移影响：
- 已验证层级：
- 未验证边界：
- 回退路径：
- 高影响动作授权：

> 独立验收不得仅引用实现者的完成声明。仅可使用 `PASS`、`FAIL`、`BLOCKED`、`NOT-RUN`、`HOLD`、`UNKNOWN`；不适用项可写 `N/A`，但不得把它解释为已通过。
