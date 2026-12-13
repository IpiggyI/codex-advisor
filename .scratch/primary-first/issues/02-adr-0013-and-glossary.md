# 02：ADR 0013 与词汇表

**要构建的内容：** 一份记录本次精简全部决定的 ADR 0013，以及与之一致的 `CONTEXT.md`。读者不读对话就能知道：删除了什么、为什么删、哪些旧 ADR 的哪些部分被取代、字符上限的定法。

**Blocked by:** 01

**Status:** resolved

## 开始前必读

- 规格全文，特别是 §问题陈述、§实施决定「词汇表、ADR、镜像与发布」。
- 01 的验收记录（继承与咨询的实测结论）。
- 现有 ADR 0001 至 0012；`CONTEXT.md`；仓库规则里「Wording of shipped text」一节（来历写进 ADR，不写进随包文本）。

## 验收

- [x] ADR 0013 用英文写成，格式与现有 ADR 一致；决定覆盖：两个原生入口及其拨盘、advisor 继承主代理、删除 worker 与能力档位、删除升级梯与依据与 `Route:` 行、删除型号段位、续发到 `ca_` 线程一律拒绝、过程咨询只服务交互主代理且只剩精简姿态、审查定级、字符上限的定法（上限在裁剪前定好，之后不放宽；数值只在测试里）。
- [x] ADR 0013 逐条写明它取代的部分：ADR 0001 与 0003（Architect 模式、分档角色池）、0002、0004、0005（由 worker 执行验收检查的部分）、0006（三档、按 advisor 拨盘选姿态、`0.4.0` 留给 grok 车道）、0007（技能描述里的 Architect 与 worker 事件）、0011、0012（`0.4.0` 留给 grok 车道）；这些 ADR 的状态行指向 ADR 0013。
- [x] ADR 0013 引用 01 的实测结论，写明日期与 Codex 版本。
- [x] `CONTEXT.md` 删除 Architect mode、Worker、Capability tier、Model segment、Mainstay、Crux、Rescue、Escalation ladder、Full posture；退役名称写进相关条目的 `_Avoid_`；改写 Native entry、Routing profile、Dial、Reduced posture、Independent acceptance、Reconcile call、Primary checks、Verification batch、Current-state handoff 中依赖已删概念的部分。
- [x] `CONTEXT.md` 不出现已删除的概念作为现行定义；`python3 tests/test_shipped_wording.py` 通过。

## Comments

已完成。ADR 0013 记录全部决定、取代关系与 01 的实测结论；九份旧 ADR 的开头加了指向 ADR 0013 的取代句，沿用 ADR 0001 至 0003 的写法，元数据里的 `status` 不变。`CONTEXT.md` 删除九个条目，退役名称写进 `_Avoid_`，并改写了九个依赖已删概念的条目；`Primary agent` 与 `Process consultation` 的定义随新设计一并改写。`tests/test_shipped_wording.py` 67/67、`tests/test_zh_mirror.py` 41/41 通过；这两项测试都不覆盖 `CONTEXT.md` 与 ADR，所以通过不证明这两份文件的内容。
