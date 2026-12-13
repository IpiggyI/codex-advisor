# 04：主代理文档改写与审查定级

**要构建的内容：** 加载技能的主代理读到的是新设计：主代理自己推进主干，只把只读取证交给 `ca_explorer`、把独立验收交给 `ca_advisor`；独立验收按三级定级与停止规则进行。文档不再描述 Architect 模式、worker、能力档位、升级梯与续用窗口。

**Blocked by:** 01

**Status:** resolved

## 开始前必读

- 规格 §实施决定「独立验收与审查定级」「散文与字符上限」、§范围之外。
- `.scratch/sibling-alignment-review/merged.md` 的「待删散文的实证判定」表（哪些段落按频次保留、压缩或删除）。
- 仓库规则里「Wording of shipped text」与「Chinese mirror of runtime docs」两节。

## 验收

- [x] 技能正文与技能描述删除 Architect 模式、worker 的委派与调度、并发写入、提交边界、能力档位；描述只列仍会触发技能的事件。
- [x] 恢复与交接参考删除升级梯、续用窗口、交接模板；剩余仍有效的内容并入技能正文或删除。
- [x] 角色契约删除 worker 契约；explorer 与 advisor 的返回格式只在一处出现。
- [x] 操作参考删除 `Route:` 行与依据的说明；检查入口与核对运行时证据各压缩为命令加一句失败后果；派发核对的「待定」消息一段改为一行指针。
- [x] 验收参考写明：advisor 每条发现带 `file:line`、触发路径、真实后果、触发前提是否常见与 `blocking`、`suggestion`、`rare` 之一；主代理先写一句真实后果与频率再定级；五类窄红线不论频率都是 `blocking`；只有 `blocking` 进返工与再审；同一改动最多两轮；同一处连续两轮出现 `blocking` 就停止打补丁，三选一；advisor 的标签只算主张。
- [x] 验收参考删除「按构建档位选 advisor」的映射，改为 advisor 继承主代理拨盘。
- [x] 文档里不出现路由配置以外的型号或拨盘；不出现「本文删去了什么」一类来历描述。
- [x] 中文副本同步；`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py`、`tests/verify.sh` 通过。

## Comments

已完成。

- `SKILL.md` 只剩：主代理自己推进主干、两个入口各自的用途、按事件读参考、Explorer 请求包、验收实际交付物、咨询。描述只列派发两个入口、需要独立验收、Advisor 返回发现三类事件。咨询一段明确写出：没有姿态块的会话（车道、原生入口）不调用过程咨询，避免车道读到姿态文件后自行开始咨询。
- `recovery.md` 与 `role-contracts.md` 连同中文副本删除。仍有效的内容：Explorer 请求包并入 `SKILL.md`；当前状态交接并入验收参考的停止规则。升级梯、续用窗口、交接模板、worker 契约不再出现。
- 返回格式只留在入口模板：`SKILL.md` 的 Explorer 包与验收参考的验收包都不再带 `RETURN` 段；`ca_advisor` 的新返回格式由 05 写进模板。
- `operations.md`：入口检查与检查器各为命令加一句失败后果；派发核对改为一段指针；删除 `Route:` 行、依据表与路由门复述；示例里的强度改为指向路由配置的占位符，文档里不再出现路由配置以外的型号或拨盘。
- 验收参考写入三级定级、五类红线、最多两轮、同一处连续两轮被挡的三选一、标签只算主张；删除按构建档位选 advisor 的映射。
- 技能界面元数据 `agents/openai.yaml` 去掉「tiered entries」与「authorized work mode」。
- 通过：`test_shipped_wording.py` 63/63、`test_zh_mirror.py` 39/39、`verify.sh`。
- 过渡状态：本提交到 05 之间，路由门仍要求 `Route:` 行，与新文档不一致；05 删除该要求。`CONTEXT.md` 的 `Complete attempt` 条目在随包文档里已无引用，规格没有要求删除，留待椰椰决定。README 与 `docs/agents/plugin-maintenance.md` 里指向已删文件与 `Route:` 行的链接由 05 与 07 处理。
