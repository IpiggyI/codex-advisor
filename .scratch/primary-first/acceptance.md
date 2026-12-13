# 0.4.0 精简：验收记录

## 01 动工前探针

2026-12-13，由主代理在 WSL 上记录。宿主 `codex-cli 0.177.3`，`multi_agent_version` 为 `v2`，提供方 `official` 来自用户 `config.toml` 的副本。

### 方法

一次性主目录建在 `/home/hyy/ca-primary-first-probe-x9vWOe/` 下，只收到 `auth.json` 与精简后的 `config.toml`。副本保留提供方、登录方式、型号默认值 `gpt-6.2-sol[high]`、`multi_agent_v2`；删除 MCP 服务器、项目信任、钩子状态、记忆、市场与插件条目，`hooks = false`，`sandbox_mode = "read-only"`。临时工作区只有一份两行的 `README.md`。用户的真实主目录未被写入。检查结束后，临时主目录连同凭据副本已删除。

继承探针的入口是 `agents/probe_inherit.toml`：名字不带 `ca_` 前缀，不写 `model` 与 `model_reasoning_effort`，`sandbox_mode = "read-only"`，要求子线程只回复 `PROBE_OK`。探针时临时主目录里没有安装插件，0.3.13 的路由门与钩子都不参与。每个父会话的命令是：

```sh
CODEX_HOME=<临时主目录> codex exec -C <临时工作区> --skip-git-repo-check --json -m <型号> -c 'model_reasoning_effort="<强度>"' -
```

提示从标准输入传入，要求父会话恰好调用一次 `spawn_agent`，参数为 `agent_type "probe_inherit"`、`fork_turns "none"`、`task_name`、`message`，加上每行列出的显式参数。父会话的拨盘取派发前最后一个 `turn_context`，子线程的拨盘取它的第一个 `turn_context`。

### 继承探针（WSL）

| 父会话拨盘 | 显式参数 | 子线程拨盘 | 父会话 | 子线程 |
|---|---|---|---|---|
| `gpt-6-luna[medium]` | 无 | `gpt-6-luna[medium]` | `01a26ed0-776c-7d01-92cc-888b2e772cfa` | `01a26ed0-954e-7743-897d-a4f1a6346cf0` |
| `gpt-6.3-astra[low]` | 无 | `gpt-6.3-astra[low]` | `01a26ed0-7b37-7222-9fea-d3fc315010e0` | `01a26ed0-9934-7532-8411-48fb5c9c7dfc` |
| `gpt-6.3-astra[medium]` | `reasoning_effort "high"` | `gpt-6.3-astra[high]` | `01a26ed0-776c-72f2-ad67-2a47dfa0fb4e` | `01a26ed0-9aa3-7022-a4c6-e329cbde64b9` |
| `gpt-6.3-astra[medium]` | `reasoning_effort "low"` | `gpt-6.3-astra[low]` | `01a26ed0-776d-7ff0-9311-379910d80767` | `01a26ed0-9aea-7ce3-9308-7821c4aa3b1a` |
| `gpt-6.3-astra[medium]` | `model "gpt-6-luna"` | `gpt-6-luna[medium]` | `01a26ed0-776c-7332-87d9-894ecf5b04ed` | `01a26ed0-9567-7060-bf68-aa38dc4b1240` |

五个父会话都以退出码 0 结束，每个子线程都回复了 `PROBE_OK`。每个子线程的 `parent_thread_id` 都是本行的父会话。

结论：在 `codex exec` 下，入口不写型号与强度时，子线程继承父会话的型号与强度。两个父会话的拨盘都不同于配置默认值，子线程各自与自己的父会话一致，所以继承来自父会话，不是配置默认值。宿主同样接受显式传入的更低强度和其他型号：前者让子线程弱于父会话，后者换掉型号并继承强度。所以 advisor 的路由门必须拒绝这两种取值，规格的设计成立。

工单 05 依赖的宿主字段，按父会话记录原样摘录：

- `spawn_agent` 的参数名：`agent_type`、`fork_turns`、`task_name`、`message`、`model`、`reasoning_effort`。
- 会话记录里的 `message` 是加密串，不是明文。路由门检查 `message` 非空时只能读钩子输入。
- `turn_context` 的拨盘字段：`model`、`effort`。
- 子线程 `session_meta` 带 `agent_role`、`parent_thread_id`，以及 `source.subagent.thread_spawn` 下的 `parent_thread_id`、`depth`、`agent_path`、`agent_nickname`、`agent_role`。

范围：只覆盖 `codex exec`，交互会话未行使。advisor 主要从交互会话派发，这一点在交互会话里未验证。

### 继承探针（Windows）

椰椰在本轮授权从 WSL 调用 Windows 侧 Codex。宿主是 `D:\Environment\nodejs\node_global\codex.cmd`，`codex-cli 0.177.3`。一次性主目录建在 `C:\Users\Shy\ca-primary-first-probe-WDyCVn\` 下，由 WSL 通过 `cmd.exe /c codex exec …` 启动，`CODEX_HOME` 经 `WSLENV` 传入；探针入口、提示与五组参数和 WSL 侧相同。

Windows 主目录用 ChatGPT 登录，上次令牌刷新在 2026-12-05，接近刷新周期。复制的凭据在临时主目录里刷新，可能连带让主目录的登录失效，所以本次改用 WSL 的 API 登录凭据和 `official` 提供方，配置副本与 WSL 侧相同。探针检查的是宿主的派发行为，与提供方无关。`C:\Users\Shy\.codex` 未被写入。检查结束后，临时主目录连同凭据副本已删除。

| 父会话拨盘 | 显式参数 | 子线程拨盘 | 父会话 | 子线程 |
|---|---|---|---|---|
| `gpt-6-luna[medium]` | 无 | `gpt-6-luna[medium]` | `01a26ed6-42b6-7be2-81aa-c05cff69efc0` | `01a26ed6-5803-77c2-b696-0b95bb9cc2e3` |
| `gpt-6.3-astra[low]` | 无 | `gpt-6.3-astra[low]` | `01a26ed6-8225-7041-82c5-2ee4a5956d40` | `01a26ed6-9a92-7802-8c31-938e63909448` |
| `gpt-6.3-astra[medium]` | `reasoning_effort "high"` | `gpt-6.3-astra[high]` | `01a26ed6-824e-7b22-8781-603bbe99c0fe` | `01a26ed6-a5ec-7cf2-85c1-dadaff14d5e4` |
| `gpt-6.3-astra[medium]` | `reasoning_effort "low"` | `gpt-6.3-astra[low]` | `01a26ed6-824e-7343-8f1a-d99d317c0633` | `01a26ed6-999a-7180-8e4c-e1ceffe91796` |
| `gpt-6.3-astra[medium]` | `model "gpt-6-luna"` | `gpt-6-luna[medium]` | `01a26ed6-824e-7303-96bd-43ed5a55a740` | `01a26ed6-9935-7e31-91be-da95a531866e` |

五个父会话都以退出码 0 结束，子线程都回复了 `PROBE_OK`，`parent_thread_id` 都指向本行的父会话。参数名、字段名与加密的 `message` 和 WSL 侧相同。结论与 WSL 侧一致，范围同样只覆盖 `codex exec`。

### 01 结论

两侧的继承探针与咨询冒烟都成立，依赖本票的工单可以开始。失效检查：宿主升级到 `0.177.3` 以后的版本、`spawn_agent` 参数或 `turn_context` 字段改名时，重跑继承探针。

### 咨询冒烟

同一临时主目录用 `codex plugin marketplace add <工作区>` 与 `codex plugin add codex-advisor@codex-advisor` 安装了 0.3.13。0.3.13 的 `route()` 对段位表以外的 `gpt-6.3-astra` 主代理给出兜底拨盘 `gpt-6.2-sol[xhigh]`，测不到咨询者跟随主代理的情形。所以只在临时缓存里把 `route()` 改为返回调用者的型号与强度（`ultra` 归一为 `xhigh`），这正是工单 03 的行为。工作区文件未改。

父会话用 `gpt-6.3-astra`，提示要求先调用一次 `process_consultation`，再原样输出返回结果。两次调用都经代码模式的 `exec` 发出。`medium` 是 Windows 配置的交互默认强度，`high` 是 WSL 配置的交互默认强度。

| 主代理拨盘 | 会话 | 结果 | 咨询者实际拨盘 | `nativeExecution` |
|---|---|---|---|---|
| `gpt-6.3-astra[medium]` | `01a26ed1-b7cb-7770-b22e-e3031d32f66c` | 成功，`plan` | `gpt-6.3-astra[medium]` | `retryCount` 0，`firstOutputMs` 8142，`elapsedMs` 8657 |
| `gpt-6.3-astra[high]` | `01a26ed1-b7cb-7c30-bd16-275eaa2bfca7` | 成功，`plan` | `gpt-6.3-astra[high]` | `retryCount` 0，`firstOutputMs` 10152，`elapsedMs` 10338 |

两次都在 180 秒的基础超时之内返回，请求轨迹核对在 `0.177.3` 上通过。样本只有两次，不代表网络较差时的耗时；0.3.12 验收里有过一次 123 秒、4 次重试后成功的 Windows 调用。

### `trace` 失败分类

脚本：[`evidence/trace_failures.py`](evidence/trace_failures.py)；输出：[`evidence/trace-failures-2026-12-13.txt`](evidence/trace-failures-2026-12-13.txt)。脚本读取 `~/.codex/sessions` 与 `/mnt/c/Users/Shy/.codex/sessions` 中 2026-09-26 以来的会话，调用与结果的配对沿用 `sibling-alignment-review/evidence/session_stats.py`，只输出会话 ID、日期、版本与插件自己的失败信息。

分类表在读取任何失败记录之前写进脚本，键是 0.3.0 至 0.3.13 所有版本里 `trace` 代码的失败信息（取自 git 历史）：

- 格式漂移：插件读不懂宿主写出的轨迹形态，包括引用缺少文件路径、引用或分片的形态被拒、解压库缺失。
- 真实不一致：轨迹可读，且宿主自己标记请求捕获不完整。
- 无法判定：缺少证据时两种解释都成立，例如轨迹里出现其他线程、没有记录任何轨迹、载荷文件缺失。

结果：

| 项目 | 数值 |
|---|---|
| 总数 | 32，与 `sibling-alignment-review` 的计数一致：11 月交互与子线程 19 次，11 月车道 10 次，12 月开发会话 3 次 |
| 一侧 | 全部在 WSL，14 个会话；Windows 侧为 0 |
| 日期 | 2026-11-23 至 2026-12-01 |
| 失败信息 | 全部是 `Actual inference request path is missing.` |
| 宿主版本（`Details.hostVersion`） | `0.171.0` 19 次，`0.172.0` 13 次 |
| 阶段 | 全部是 `request_verification` |
| 分类 | 格式漂移 32，真实不一致 0，无法判定 0 |

依据：0.3.12 及更早版本只读带 `path` 的请求引用，宿主改写分片引用之后，每次核对都在这一步失败。0.3.13（2026-12-01 发布）开始读取分片引用。2026-12-01 的 3 次开发会话失败发生在 0.3.13 的开发过程中，会话里同时出现 `0.3.12` 与 `0.3.13` 的缓存路径，失败信息仍是旧读取器的那一句。0.3.13 发布后，12 月的使用会话里没有 `trace` 失败：交互与子线程 44 次调用，车道 14 次调用。本次咨询冒烟在 `0.177.3` 上也通过了请求轨迹核对。

交椰椰决定：这 32 次失败没有一次是请求轨迹核对发现的真实不一致，全部是宿主改变轨迹格式造成的误报。请求轨迹核对的去留由椰椰决定，本票不改那段代码。本分类只覆盖 `trace` 代码；请求核对也会给出 `mismatch`、`tools`、`context` 代码，这些不在本次分类范围内。

## 05 两个入口与结构化路由门

2026-12-13，由主代理在 WSL 上记录。宿主 `codex-cli 0.177.3`。

### 确定性检查

- `sh tests/verify.sh` 通过，四组都跑了：安装、运行时、咨询、钩子。钩子组包含 `verify-hooks.py` 与 `verify-routing.py`（15 个用例），两者都执行 `hooks.json` 里的原样命令。
- `test_shipped_wording.py` 31/31、`test_zh_mirror.py` 9/9、`test_version_manual.py`、`test_consultation_native_corpus.py`、`test_consultation_upgrade.py` 通过。
- 变异检查，每项改动后都已改回：
  - 路由检查分别去掉入口清单、advisor 强度下限、续发拒绝、`fork_turns` 检查、advisor 型号检查，`verify-routing.py` 每次都失败（1 至 18 个用例）。
  - 派发核对分别去掉 advisor 强度下限、去掉 advisor 型号检查、不读主代理拨盘，`verify-hooks.py` 每次都失败。
  - 检查器改为取父会话第一个 `turn_context`，或去掉时间截断，运行时组都失败。

### 回环检查

椰椰在本轮授权跳过一次性主目录的钩子信任。命令为 `python3 tests/verify-routing-host.py --allow-hook-trust-bypass`，结果 `verified: true`，输出见 [`evidence/routing-host-2026-12-13.json`](evidence/routing-host-2026-12-13.json)。主代理拨盘是 `gpt-6.2-sol[medium]`，提供方是本地回环服务，不用凭据。

| 调用 | 结果 |
|---|---|
| 派发旧入口 `ca_worker_crux_m` | 拒绝，信息列出 `ca_advisor, ca_explorer` |
| `ca_explorer` 传 `high` | 拒绝，信息含 `xhigh or max` |
| `ca_advisor` 传 `low` | 拒绝，信息含主代理强度 `medium` 与合法取值 |
| `ca_advisor` 传 `model "gpt-6-luna"` | 拒绝，信息含主代理型号 |
| `ca_explorer` 传 `xhigh` | 放行，子线程 `gpt-6-luna[xhigh]` |
| `ca_advisor` 不传强度 | 放行，子线程 `gpt-6.2-sol[medium]` |
| 向 explorer 线程 `followup_task`、向 advisor 线程 `send_message` | 都拒绝，信息要求开新线程 |
| 同一回复并行派发 `ca_explorer[max]` 与 `ca_advisor` 传 `high` | 都放行，子线程 `gpt-6-luna[max]` 与 `gpt-6.2-sol[high]` |

每个放行的派发，主代理后续请求里都有对应的 `PostToolUse` 确认行。所以宿主在 `PostToolUse` 事件里提供 `tool_use_id`，advisor 的派发核对能从父会话读到主代理拨盘。四个子线程收到的加密 `message` 哈希与派发时一致。

### 实机派发

椰椰在本轮授权。方法：

- 一次性主目录建在 `/home/hyy/` 下。它收到 `auth.json` 与精简后的 `config.toml`，配置由 [`evidence/live_setup.py`](evidence/live_setup.py) 生成。
- 副本保留提供方、登录方式、型号默认值 `gpt-6.2-sol[high]`、`service_tier`，打开 `hooks` 与 `multi_agent_v2`，保留 `[features.code_mode]`，沙箱为只读。
- 插件由工作区经本地市场安装。缓存目录名仍是 `0.3.13`，因为版本号到 07 才改。钩子脚本和 `hooks.json` 与工作区逐字节一致。配套安装器写入 `ca-advisor.toml` 与 `ca-explorer.toml`。
- 父会话命令：`codex exec --json --dangerously-bypass-hook-trust -m gpt-6.3-astra -c 'model_reasoning_effort="low"' -`。提示要求在同一回复里并行派发两个入口，advisor 不传型号与强度。

摘要由 [`evidence/live_read.py`](evidence/live_read.py) 读出，见 [`evidence/live-dispatch-2026-12-13.txt`](evidence/live-dispatch-2026-12-13.txt)。父会话是 `01a26f2e-56a7-7752-bbf5-f3ae92bc0bcc`，拨盘 `gpt-6.3-astra[low]`。

| 入口 | 显式参数 | 子线程拨盘 | 子线程 | `PostToolUse` | 检查器 |
|---|---|---|---|---|---|
| `ca_explorer` | `reasoning_effort "xhigh"` | `gpt-6-luna[xhigh]` | `01a26f2e-7762-7330-a554-71b7fbc9818d` | 确认行 | `--effort xhigh` 退出码 0；`--effort max` 退出码 1 |
| `ca_advisor` | 无 | `gpt-6.3-astra[low]` | `01a26f2e-87f0-7402-92ce-7881e8740949` | 确认行 | 不传 `--effort` 退出码 0；`--effort high` 退出码 1 |

- 两次派发在同一回复里发出，路由检查放行两次，拒绝 0 次。主代理随后调用 `wait_agent`，`codex exec` 以退出码 0 结束。
- 两个子线程的沙箱都是 `read-only`，权限配置是 `managed`。
- advisor 子线程的拨盘与父会话一致，与配置默认值不同，所以它继承自主代理，不是配置默认值。
- 检查结束后，临时主目录、插件源副本、工作区与凭据副本都已删除。用户的真实主目录未被写入。

两项依赖由真实会话的计数核对，只统计数量：

- 椰椰的配置带 `[features.code_mode]`，咨询冒烟里的工具调用也经代码模式 `exec` 发出。`~/.codex/sessions` 里 12 月的会话中，`spawn_agent` 都记录为 `collaboration` 命名空间的 `function_call`，共 7 次；经代码模式 `exec` 发出的为 0 次。所以路由检查按 `tool_use_id` 找调用的做法适用于真实路径。
- 同一批 86 个会话里，`session_meta` 86 行与 `turn_context` 118 行的时间戳都是 `dddd-dd-ddTdd:dd:dd.dddZ` 形式。检查器按字符串比较时间，所以只接受这一形式，其他形式明确报错。

### 05 结论

验收各项都已满足。范围：实机派发只覆盖 WSL 上的 `codex exec`，交互会话与 Windows 侧未行使。失效检查：宿主升级到 `0.177.3` 以后的版本、`PostToolUse` 不再提供 `tool_use_id`、`spawn_agent` 改经代码模式记录，或时间戳形式变化时，重跑回环检查与实机派发。

## 03 与 05 的独立验收

2026-12-13，第一轮。插件 advisor 经 fable-advisor 的 `codex` 车道以 `--scene review` 派发，路由为 `role=advisor tier=mainstay`。runner 提交的拨盘是 `gpt-6.3-astra[medium]`，这是提交值，不是观测值。会话 `01a26f32-b616-7113-9b9a-0633a65f7217`，回执 `error_class: complete`，车道只读，没有改动文件。

- 验收包写明两个提交（03 为 `7bdebc3`，05 为 `5eb175d`）、规格的约束性章节、两张工单的验收条件、主代理的检查与证据位置，并禁止车道写文件、跑测试、调用 `codex` 或任何咨询工具。
- 车道调用了 6 次工具。它读了两张工单、规格相关章节、03 的脚本差异、05 的钩子、检查器与安装器差异、两个入口模板、`hooks.json`、路由配置、`verify-routing.py` 全文，以及 `verify-hooks.py`、`verify.sh`、`verify-consultation.py` 的相关断言和本记录的证据文件。
- 结论：ACCEPT，没有发现。它没有重跑测试，以记录的证据为准；它指出实机证据只覆盖 WSL 的 `codex exec`。
- 结论里的「第二轮」一词来自 dispatch.mjs 自动收集的 `review.diff`。那份差异取的是 HEAD 与工作区之差，只含本任务以外的未跟踪文件，其中有别的审查记录。车道按验收包里的提交命令审查了正确的改动。这是第一轮。
- 没有发现，所以没有需要定级或返工的项。

## 06 字符上限与散文裁剪

2026-12-13，由主代理记录。

### 上限的定法

`tests/test_context_budget.py` 在功能删除（02 至 05）完成之后、裁剪之前写入上限。测试覆盖每份随包 Markdown 与每个入口模板的 `developer_instructions`，以及两者的总和。未登记上限的随包 Markdown 或入口模板、已登记但缺失的文件，都报 FAIL。中文副本不随包，不在覆盖范围内。上限按裁剪计划定：每个文件的上限等于计划裁掉复述之后的大小加少量余量；不打算裁剪的 `consult-posture.md`（钩子原样注入的标准文本）和两个入口说明，上限略高于实测值。

定值时的实测（输出见 [`evidence/context-budget-before-trim-2026-12-13.txt`](evidence/context-budget-before-trim-2026-12-13.txt)）：

| 文件 | 定值时字符数 | 上限 | 裁剪后字符数 |
|---|---:|---:|---:|
| `skills/orchestration/SKILL.md` | 3,886 | 3,600 | 3,526 |
| `references/consult-posture.md` | 1,677 | 1,700 | 1,677 |
| `references/independent-acceptance.md` | 3,166 | 2,700 | 2,531 |
| `references/operations.md` | 2,620 | 2,400 | 2,351 |
| `references/routing-profile.md` | 543 | 600 | 543 |
| `agents/ca-advisor.toml` 的 `developer_instructions` | 1,397 | 1,400 | 1,397 |
| `agents/ca-explorer.toml` 的 `developer_instructions` | 651 | 700 | 651 |
| 合计 | 13,940 | 12,900 | 12,676 |

定值时 4 项失败，裁剪后 8/8 通过（[`evidence/context-budget-after-trim-2026-12-13.txt`](evidence/context-budget-after-trim-2026-12-13.txt)）。上限没有改动。

### 失败演示

裁剪后给 `routing-profile.md` 临时追加 82 个字符，测试报 `FAIL  skills/orchestration/references/routing-profile.md: 625 characters exceeds cap 600`，`7/8 passed, 1 failed`，退出码 1，输出见 [`evidence/context-budget-overflow-2026-12-13.txt`](evidence/context-budget-overflow-2026-12-13.txt)。恢复后文件与提交一致。另外两条路径也核对过：新增一份未登记的 `references/unregistered-probe.md` 时报 `no registered cap`；临时移走 `routing-profile.md` 时报 `file is missing`。两份临时改动都已撤回。

### 裁剪内容

- 只复述钩子检查的句子：`operations.md` 删去「向 `ca_` 线程续发会被拒绝」与「更低的强度会被拒绝」；派发核对一段只留「每次派发有一行 `PostToolUse` 输出，没有时运行检查器」与检查器命令。
- 一条规则只留一处：
  - 「何时需要独立验收」的风险判断从验收参考移到 `SKILL.md`，因为决定发生在读验收参考之前；验收参考删去「判断是否需要」一节。
  - `SKILL.md` 的咨询一节删去与 `process_consultation` 工具描述重复的部分（不接受参数、返回值、失败时的报告方式），以及与姿态块重复的「咨询不授予授权」。
  - 发现的格式（`file:line`、触发路径等）只留在 `ca_advisor` 模板；验收参考只写「每条发现带一个标签，标签只是主张」。验收包里「检查完整差异」一句与模板重复，删去。
  - `SKILL.md` 与 `operations.md` 删去「advisor 以你的模型与强度运行」的复述，这一条只留在路由配置。
  - 两份参考开头的「何时读本文」与 `SKILL.md` 的按事件读取清单重复，删去。
- 保留的判断：委派与验收的判断、并行容量、权限观察，以及三个标签的定义。标签定义在模板和验收参考里各有一份：前者供 advisor 打标签，后者供主代理定级，两处的读者不同。
- 中文副本同步了同样的裁剪。

### 检查

`sh tests/verify.sh` 退出码 0；`test_context_budget.py` 8/8、`test_shipped_wording.py` 31/31、`test_zh_mirror.py` 9/9、`test_version_manual.py`、两个咨询语料测试通过；`git diff --check` 无输出。

## 07 发布 0.4.0

2026-12-13，由主代理记录。本节先记录本地部分；推送与两侧更新在椰椰授权后补记。

### 本地改动

- `plugins/codex-advisor/.codex-plugin/plugin.json`：版本 `0.4.0`；描述、关键词、短描述、长描述与默认提示改为两个入口、结构化路由检查、派发核对、只服务交互主会话的过程咨询和分级独立验收，不再提十七个入口、档位、worker 与 Architect 模式。
- `README.md`：按两个入口重写，新增「Use」「Route gate and dispatch check」「Independent acceptance」「Process consultation and posture」四节；「Check and update」写明安装器不删除文件，并给出两侧清理旧入口文件的命令。清理列表等于仓库历史中 `plugins/codex-advisor/agents/` 下出现过、当前不再发布的全部模板名：`c64bc21`（0.3.13）的十七个，加更早版本的二十三个（0.3.0 的四个 `ca-*` 旧名、0.2.x 的十一个 `ca-*-light/standard/senior`、0.1.x 的八个 `codex-advisor-*`）。两侧真实目录（只列文件名）都只有 0.3.13 的十七个文件。
- `docs/releases/0.4.0.html`：沿用 `0.3.13.html` 的样式表、侧栏、首屏与主题脚本，首屏结构图改为两栏。本版说明八章（安装与更新、使用方式、两个入口、路由检查与派发核对、独立验收、过程咨询、中文镜像与检查、本版边界），相对上一版一章写明破坏性变更（旧入口名、`Route:` 行、Architect 模式）。说明书里的行为陈述逐条对照了当前代码与随包文档：钩子等待 `WAIT_SECONDS = 2`、咨询时限 180/300 秒、失败上限 `FAILURE_LIMIT = 3`、`route()` 拒绝带入口身份或子线程来源的调用者而放行 `exec` 来源、`catalog` 与 `pairing` 失败码。合计字符数 76,294 是 `c64bc21` 的随包 Markdown 全文加入口 `developer_instructions`，与 `test_context_budget.py` 的口径相同。
- 插件维护规程在 05 与 06 中已经改完；本票扫描 `docs/agents/plugin-maintenance.md`，没有残留的十七个入口、档位、段位或 Architect 模式描述。第 138 行指向 ADR-0006 的链接是历史决定的文件名，保留。

### 检查

输出见 [`evidence/release-0.4.0-checks-2026-12-13.txt`](evidence/release-0.4.0-checks-2026-12-13.txt)。

- `sh tests/verify.sh` 退出码 0，包含 `verify-hooks.py`、`verify-routing.py` 与咨询组。
- `test_consultation_native_corpus.py`、`test_consultation_upgrade.py`、`test_context_budget.py`（8/8，合计 12,676）、`test_shipped_wording.py`（31/31，含 `README.md`）、`test_version_manual.py`（3/3）、`test_zh_mirror.py`（9/9）都以退出码 0 结束；`git diff --check` 无输出。
- 说明书用 HTML 解析检查过标签配对、重复 `id` 与页内锚点，没有问题；用无头 Chromium 在 1400 与 420 像素宽度下渲染首屏，结构图两栏、事实栏与侧栏显示正常。
- `git diff --stat c64bc21 -- plugins/codex-advisor/hooks/hooks.json` 无输出：钩子定义自 0.3.13 起没有变化。新版本装在新的缓存目录，信任能否沿用没有记录证明（`.scratch/release-0.3.10/acceptance.md` 记为未验证），而规格把 WSL 钩子不运行列为推断风险，所以安装后仍请椰椰在两侧新会话里查看 `/hooks`；查看之前，钩子运行记为未验证。

### 待椰椰授权

- `tests/verify-routing-host.py --allow-hook-trust-bypass` 在最终状态上重跑：05 的运行在 `5eb175d` 上通过，之后的提交没有改动钩子脚本与模板，只改了随包散文、README、清单与说明书；重跑需要当次授权。
- 推送到 `origin`；推送后两侧升级市场、重装插件、运行配套安装器与 `--check`；可选地删除两侧的旧入口文件。
- 两侧全局 `~/.codex/AGENTS.md` 平台适配段第 128 至 131 行以 Architect 模式、worker 与升级为触发条件，需要改写。
