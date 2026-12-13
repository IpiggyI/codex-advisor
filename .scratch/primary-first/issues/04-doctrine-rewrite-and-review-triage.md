# 04：主代理文档改写与审查定级

**要构建的内容：** 加载技能的主代理读到的是新设计：主代理自己推进主干，只把只读取证交给 `ca_explorer`、把独立验收交给 `ca_advisor`；独立验收按三级定级与停止规则进行。文档不再描述 Architect 模式、worker、能力档位、升级梯与续用窗口。

**Blocked by:** 01

**Status:** ready-for-agent

## 开始前必读

- 规格 §实施决定「独立验收与审查定级」「散文与字符上限」、§范围之外。
- `.scratch/sibling-alignment-review/merged.md` 的「待删散文的实证判定」表（哪些段落按频次保留、压缩或删除）。
- 仓库规则里「Wording of shipped text」与「Chinese mirror of runtime docs」两节。

## 验收

- [ ] 技能正文与技能描述删除 Architect 模式、worker 的委派与调度、并发写入、提交边界、能力档位；描述只列仍会触发技能的事件。
- [ ] 恢复与交接参考删除升级梯、续用窗口、交接模板；剩余仍有效的内容并入技能正文或删除。
- [ ] 角色契约删除 worker 契约；explorer 与 advisor 的返回格式只在一处出现。
- [ ] 操作参考删除 `Route:` 行与依据的说明；检查入口与核对运行时证据各压缩为命令加一句失败后果；派发核对的「待定」消息一段改为一行指针。
- [ ] 验收参考写明：advisor 每条发现带 `file:line`、触发路径、真实后果、触发前提是否常见与 `blocking`、`suggestion`、`rare` 之一；主代理先写一句真实后果与频率再定级；五类窄红线不论频率都是 `blocking`；只有 `blocking` 进返工与再审；同一改动最多两轮；同一处连续两轮出现 `blocking` 就停止打补丁，三选一；advisor 的标签只算主张。
- [ ] 验收参考删除「按构建档位选 advisor」的映射，改为 advisor 继承主代理拨盘。
- [ ] 文档里不出现路由配置以外的型号或拨盘；不出现「本文删去了什么」一类来历描述。
- [ ] 中文副本同步；`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py`、`tests/verify.sh` 通过。
