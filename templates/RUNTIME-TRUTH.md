# Runtime Truth Record

- 记录时间: `<YYYY-MM-DDTHH:MM:SSZ>`
- 记录人: `<RECORDER>`
- 环境: `<OS-AND-TOOL-VERSION>`

| 项目 | 期望 | 实际 | 证据 | 失效条件 |
|---|---|---|---|---|
| 主协调路由 | `${MAIN_PROVIDER}` / `${MAIN_MODEL}` | `UNKNOWN` | `<EVIDENCE>` | 新会话或配置变更 |
| Worker 路由 | `${WORKER_PROVIDER}` / `${WORKER_MODEL}` | `UNKNOWN` | `<EVIDENCE>` | 新任务或配置变更 |
| 审批状态 | `<EXPECTED>` | `UNKNOWN` | `<EVIDENCE>` | 会话变化 |
| 文件权限 | `<EXPECTED>` | `UNKNOWN` | `<EVIDENCE>` | 环境变化 |

冲突来源并列保留；静态配置不是运行时事实。
