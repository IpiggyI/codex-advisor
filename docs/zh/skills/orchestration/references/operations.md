# 原生操作

派发 `ca_explorer` 或 `ca_advisor` 之前读本文。从已安装的技能解析脚本：

~~~sh
skill_dir=<directory-containing-SKILL.md>
installer="$skill_dir/../../scripts/install-agents.sh"
runtime_inspector="$skill_dir/../../scripts/inspect-agent-runtime.sh"
~~~

## 检查入口

在一个任务里首次派发某个入口之前，运行 `sh "$installer" --check-role explorer` 或 `--check-role advisor`。检查失败时，该调用保持待定，直到 companion installer 修复安装；独立工作可以继续。

## 派发

~~~text
agent_type: ca_explorer
fork_turns: none
task_name: trace_config_loading
reasoning_effort: <routing profile 里的强度>
message: <Explorer 请求包>
~~~

- `ca_explorer` 每次派发都传 `reasoning_effort`，取值来自 [routing profile](routing-profile.md) 里它的拨盘。
- `ca_advisor` 不传 `model`；它以你的模型与强度运行。只在调高强度时传 `reasoning_effort`；更低的强度会被拒绝。
- 每次调用都开新线程，并有自己的 `task_name`。向已有的 `ca_` 线程续发会被拒绝；请重新派发。
- 已安装的入口只由 companion installer 写入。不要为改变拨盘而编辑入口文件或 primary 设置。

## 检查派发证据

`PostToolUse` 钩子给每次 `ca_` 派发加一行：确认行，或写明期望值与实际值的待定消息。没有这一行说明钩子没有运行，例如它在 `/hooks` 里未受信任；这时运行检查器：

~~~sh
sh "$runtime_inspector" --agent ca_explorer --effort <派发时的强度> <native-thread-id>
sh "$runtime_inspector" --agent ca_advisor [--effort <调高后的强度>] <native-thread-id>
~~~

检查失败或缺失时，依赖该线程的工作保持待定。绝不从角色的自述推断实际设置。

## 在容量内调度

从宿主限额和活跃代理确定可用的位置。互相独立的 Explorer 问题可以并行；只有原生事件显示生命周期重叠时，才声称并行执行。

## 观察权限

两个入口都请求只读权限，宿主可能重新套用父级更宽的权限。记录实际的沙箱策略和权限配置，并比较作用范围内文件的前后状态。在更宽的权限下，只有不要求硬隔离、且作用范围内的状态确认没有改动时才继续；报告为行为上的只读运行。观察到改动，或所需的隔离不可用，都会阻止受影响的验收。作用范围内的文件未变，不能证明范围外没有写入。
