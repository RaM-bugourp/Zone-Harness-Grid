# 任务卡 / Task Envelope

- work_item_id: `<STABLE-WORK-ITEM-ID>`
- external_task_ref: `<EXTERNAL-REFERENCE-OR-N/A>`
- attempt_id: `<ATTEMPT-ID>`
- Owner: `<OWNER>`
- 状态: `HOLD`

> `work_item_id` 在工作项生命周期内稳定；`external_task_ref` 只关联外部 issue / 工单；`attempt_id` 每次执行或重试唯一。三者不得混用。
- 所属计划 / 切片：
- 范围：
- 非目标：
- 保护项：
- 局部修复豁免理由（不适用则写 N/A）：
- 输入与事实源：
- 获准路径和动作：
- 禁止动作：

## 契约摘要与引用

> `.workbench` 只记录摘要和引用。OpenAPI、protobuf、GraphQL、数据库 schema、类型定义及真实实现以项目既有事实源为准，不在此复制成第二事实源。

- Producer：
- Consumer：
- 契约 Owner：
- 事实源路径 / 版本：
- 输入 / 输出：
- 错误语义：
- 兼容性 / 迁移要求：

## 验收条件
1. `<AC>`

## 验证命令
```console
<COMMAND>
```

- 契约验证命令：`NOT-RUN`

## Worker handoff
- 使用 `HANDOFF.md`，并逐字复用本卡的 `work_item_id`、`external_task_ref` 和 `attempt_id`。
- 实际变更、自测命令与退出码、证据位置及产生时间、未覆盖边界和建议复验命令不得省略。
