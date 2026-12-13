# 05：入口收为两个，路由门改读结构化参数

**要构建的内容：** 主代理只能派发 `ca_explorer` 与 `ca_advisor`，不写 `Route:` 行，同一轮可以并行派发。explorer 固定 `gpt-6-luna`；advisor 继承主代理的型号与强度，传入更低的强度会被拒。派发了旧入口、或向 `ca_` 线程续发时被拒，拒绝信息写明合法取值。派发核对、安装器与检查器按新入口工作。

**Blocked by:** 03、04

**Status:** resolved

## 开始前必读

- 规格 §实施决定「角色与原生入口」「路由配置」「路由检查（`PreToolUse`）」「派发核对（`PostToolUse`）」「配套安装器与运行时检查器」、§测试决定。
- 01 的继承探针结论（宿主如何处理不写型号的入口与显式传入的取值）。
- ADR 0008（安装器不删除旧文件名）；仓库规则里「Canonical notation」与「Chinese mirror」两节。

## 验收

- [x] 新增 `ca_explorer`（`gpt-6-luna`，允许 `xhigh` 与 `max`，默认 `xhigh`，强度由调用方传入）与 `ca_advisor`（不写 `model` 与强度）及其中文副本；删除 17 个旧入口及其中文副本。
- [x] 路由配置只留 explorer 的拨盘行、advisor 继承主代理的声明、强度排序与宿主强度别名；删除能力档位、依据表、型号段位表、兜底拨盘、独立验收映射、「Declared assumptions」、固定强度清单；中文副本同步。
- [x] 路由检查删除 `Route:` 行解析与档位、依据代码；对 `ca_` 派发检查入口存在、`task_name` 与 `message` 非空、`fork_turns` 为 `none`、explorer 强度在入口范围内、advisor 的 `model` 若给出须等于主代理型号、`reasoning_effort` 若给出不得低于主代理当前强度（取父会话该调用前最后一个 `turn_context`）。
- [x] 入口不存在时拒绝信息列出现有入口名；每条拒绝信息写明合法取值。
- [x] 续发：保留 `followup_task` 与 `send_message` 的匹配器；目标是 `ca_` 线程时拒绝并提示开新线程；删除续用窗口、续发拨盘核对与 30 分钟常量。
- [x] 派发核对：explorer 实际拨盘须等于入口型号与派发强度；advisor 实际型号须等于主代理型号、强度不低于主代理；不符时给出写明期望值与实际值的「待定」消息。
- [x] 安装器只写两个入口，`--check-role` 接受 `explorer` 与 `advisor`，不删除旧文件；检查器对不固定型号的入口从父会话取期望拨盘。
- [x] 钩子用例全部走 `hooks.json` 原样命令，覆盖规格 §测试决定接缝一列出的每一项，包括同一轮并行派发两个入口都放行；每条改写的拒绝信息有一个断言含合法取值的用例。
- [x] 中文镜像测试允许模板与副本都不写 `model` 与强度键；措辞测试删除段位检查、锚点列表只剩 `gpt-6-luna`；`AGENTS.md` 的「Canonical notation」与「Chinese mirror」两节随之改写。
- [x] `tests/verify.sh`、`tests/verify-hooks.py`、`tests/verify-routing.py`、`tests/verify-routing-host.py`、咨询相关测试、`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py` 全部通过。
- [x] 在临时 `CODEX_HOME` 安装后实机派发两个入口各一次，结果写进验收记录。

## Comments

已完成，验收记录见 [`acceptance.md` §05](../acceptance.md#05-两个入口与结构化路由门)。

- 两个入口：`ca_explorer` 固定 `gpt-6-luna`，不固定强度；`ca_advisor` 不写 `model` 与强度。17 个旧入口及中文副本已删除。advisor 模板写入返回格式：每条发现带 `file:line`、触发路径、真实用户后果、前提是否常见，以及 `blocking`、`rare`、`suggestion` 之一。三个标签的含义写在模板里，因为 advisor 要按它打标签；主代理的定级规则仍只在验收参考里。
- 路由配置只剩锚点句、记法、explorer 拨盘行、advisor 继承声明、强度排序与宿主别名表。强度排序一行改为 `Effort order:`，`consult_context.load_profile` 随之改读这一行。原来的「Compare effort second」以段位比较为前提，段位已删除。
- 路由检查只读结构化参数，按规格的顺序检查，每条拒绝信息都写明合法取值。规格之外的三处取舍：
  - `ca_explorer` 若传入 `model` 且不等于模板型号，也拒绝，信息要求不传 `model`。依据：规格写明「explorer 固定 `gpt-6-luna`」；01 显示宿主会采用显式传入的型号。
  - 放行的派发不再输出任何内容。旧版输出「route declaration checked」一行，它只复述钩子做过检查，路由声明删除后已无内容可复述。拒绝用例证明钩子确实在运行。
  - `ca_advisor` 不传 `model` 与强度时，路由检查不读父会话；只有显式取值才需要主代理拨盘。
- 派发核对：advisor 的期望值取父会话在该调用之前最后一个 `turn_context`，按 `tool_use_id` 定位调用，与路由检查共用一个函数。宿主在 `PostToolUse` 里提供 `tool_use_id`，由回环检查与实机派发证实。
- 检查器：不固定型号的入口，从父会话里时间早于子线程 `session_meta` 的最后一个 `turn_context` 取期望拨盘；`--effort` 用于调高过强度的派发。时间按字符串比较，只接受宿主现有的毫秒 UTC 形式，其他形式明确报错。
- `operations.md` 与模板描述统一为：advisor 不传 `model`，只在调高强度时传 `reasoning_effort`。路由配置原本就允许调高，路由检查也允许，原文与此冲突。
- 咨询语料检查的型号来源改为宿主目录里的全部型号，按请求模式分组。咨询者跟随调用者的型号，路由配置里已没有 advisor 行。
- `docs/agents/plugin-maintenance.md` 里描述钩子、路由测试、检查器、语料检查与路由值调整的段落已按新行为改写，原指向 `#declare-every-route` 与 `#read-the-dispatch-check` 的链接改为 `#check-the-dispatch-evidence`。`AGENTS.md` 的两节已改写。
- 留给 07：`plugin.json` 的描述与关键词仍写 17 个入口与档位；README 仍链接已删的锚点（`#acceptance-mapping` 等）。
- `hooks.json` 未改，所以两侧无需为本票重新审查 `/hooks`。
