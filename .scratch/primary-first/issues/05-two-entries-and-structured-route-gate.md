# 05：入口收为两个，路由门改读结构化参数

**要构建的内容：** 主代理只能派发 `ca_explorer` 与 `ca_advisor`，不写 `Route:` 行，同一轮可以并行派发。explorer 固定 `gpt-6-luna`；advisor 继承主代理的型号与强度，传入更低的强度会被拒。派发了旧入口、或向 `ca_` 线程续发时被拒，拒绝信息写明合法取值。派发核对、安装器与检查器按新入口工作。

**Blocked by:** 03、04

**Status:** ready-for-agent

## 开始前必读

- 规格 §实施决定「角色与原生入口」「路由配置」「路由检查（`PreToolUse`）」「派发核对（`PostToolUse`）」「配套安装器与运行时检查器」、§测试决定。
- 01 的继承探针结论（宿主如何处理不写型号的入口与显式传入的取值）。
- ADR 0008（安装器不删除旧文件名）；仓库规则里「Canonical notation」与「Chinese mirror」两节。

## 验收

- [ ] 新增 `ca_explorer`（`gpt-6-luna`，允许 `xhigh` 与 `max`，默认 `xhigh`，强度由调用方传入）与 `ca_advisor`（不写 `model` 与强度）及其中文副本；删除 17 个旧入口及其中文副本。
- [ ] 路由配置只留 explorer 的拨盘行、advisor 继承主代理的声明、强度排序与宿主强度别名；删除能力档位、依据表、型号段位表、兜底拨盘、独立验收映射、「Declared assumptions」、固定强度清单；中文副本同步。
- [ ] 路由检查删除 `Route:` 行解析与档位、依据代码；对 `ca_` 派发检查入口存在、`task_name` 与 `message` 非空、`fork_turns` 为 `none`、explorer 强度在入口范围内、advisor 的 `model` 若给出须等于主代理型号、`reasoning_effort` 若给出不得低于主代理当前强度（取父会话该调用前最后一个 `turn_context`）。
- [ ] 入口不存在时拒绝信息列出现有入口名；每条拒绝信息写明合法取值。
- [ ] 续发：保留 `followup_task` 与 `send_message` 的匹配器；目标是 `ca_` 线程时拒绝并提示开新线程；删除续用窗口、续发拨盘核对与 30 分钟常量。
- [ ] 派发核对：explorer 实际拨盘须等于入口型号与派发强度；advisor 实际型号须等于主代理型号、强度不低于主代理；不符时给出写明期望值与实际值的「待定」消息。
- [ ] 安装器只写两个入口，`--check-role` 接受 `explorer` 与 `advisor`，不删除旧文件；检查器对不固定型号的入口从父会话取期望拨盘。
- [ ] 钩子用例全部走 `hooks.json` 原样命令，覆盖规格 §测试决定接缝一列出的每一项，包括同一轮并行派发两个入口都放行；每条改写的拒绝信息有一个断言含合法取值的用例。
- [ ] 中文镜像测试允许模板与副本都不写 `model` 与强度键；措辞测试删除段位检查、锚点列表只剩 `gpt-6-luna`；`AGENTS.md` 的「Canonical notation」与「Chinese mirror」两节随之改写。
- [ ] `tests/verify.sh`、`tests/verify-hooks.py`、`tests/verify-routing.py`、`tests/verify-routing-host.py`、咨询相关测试、`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py` 全部通过。
- [ ] 在临时 `CODEX_HOME` 安装后实机派发两个入口各一次，结果写进验收记录。
