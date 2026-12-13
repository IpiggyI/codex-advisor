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
