# Worker Handoff

## 任务信封

- work_item_id: `<STABLE-WORK-ITEM-ID>`
- external_task_ref: `<EXTERNAL-REFERENCE-OR-N/A>`
- attempt_id: `<ATTEMPT-ID>`
- Worker: `<WORKER>`
- 日期: `<YYYY-MM-DD>`
- 状态: `NOT-RUN`

> `work_item_id` 标识稳定工作项；`external_task_ref` 仅关联外部系统；`attempt_id` 标识一次具体执行。重试应保留 `work_item_id`，并创建新的 `attempt_id`。

## 实际变更

- 文件 / 范围：
- 行为变化：
- 未改动保护项：

## 自测与证据

| 命令或步骤 | cwd / 环境 | 退出码 / 结果 | 证据位置 | 证据产生时间 | 状态 |
|---|---|---|---|---|---|
| `<COMMAND>` | `<CONTEXT>` | `NOT-RUN` | `<EVIDENCE>` | `<YYYY-MM-DDThh:mm:ssZ>` | `NOT-RUN` |

## 边界与复验

- 未覆盖边界：
- 已知阻碍 / 风险：
- 建议独立复验命令：
- 需要 Owner 决策：
