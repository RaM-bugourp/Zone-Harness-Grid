# 工作区模式

初始化模式: `<native|adapter|minimal>`

## Native

`.workbench/` 是本项目的原生协作规范层。计划、任务信封、handoff、验收、记忆和运行时事实均使用框架模板；业务代码与真实契约仍留在项目原事实源。

- 适用：新项目或尚无同类治理结构的项目。
- 初始化：`python -I scripts/workspace.py init <TARGET> --mode native`
- 要求：完整维护 manifest 与所有受管模板。

## Adapter

保留项目已有 issue、计划、ADR 或交付流程，`.workbench/` 只保存稳定 ID、摘要、外部引用和映射，不复制既有事实源。

- 适用：已有成熟治理系统，需要 Agent 可读的轻量适配层。
- 初始化：`python -I scripts/workspace.py init <TARGET> --mode adapter`
- 要求：在 `WORKSPACE-MODE.md` 记录每类信息的项目事实源与 `.workbench` 映射。

## Minimal

只安装任务、handoff、验收、运行时事实和安全入口，不安装完整计划与记忆模板。

- 适用：短期、局部、低风险工作；不适用于跨模块持久化、权限变化或整项目交付。
- 初始化：`python -I scripts/workspace.py init <TARGET> --mode minimal`
- 升级条件：范围扩大时停止执行，改用 Native 或 Adapter，并重新确认授权。

模式不是权限声明。任何模式都必须服从宿主约束、项目 Owner 授权及证据边界。

## 模式生命周期

模式扩展先运行只读计划，例如：

```console
python -I scripts/workspace.py upgrade-plan <TARGET> --mode native
```

仅当计划中的所有项均为 `keep` 或 `add` 时，才可显式应用纯增量扩展：

```console
python -I scripts/workspace.py mode-apply <TARGET> --mode native --confirm-apply
```

`mode-apply` 不覆盖本地定制，不自动处理缺失、退役、未知或需复核项；出现这些分类时先人工解决，再重新生成计划。模式降级会返回冲突，不会静默删除受管文件。

替换受管定制是破坏性重置，不是升级：

```console
python -I scripts/workspace.py reset <TARGET> --mode native --confirm-reset
```

`reset` 会用当前模式模板替换受管文件并保留 unmanaged 文件。执行前须审阅 `inspect` 和升级计划；不确定时不要重置。
