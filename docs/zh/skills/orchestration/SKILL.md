---
name: orchestration
description: "在派发 `ca_explorer` 取只读证据、派发 `ca_advisor` 做 independent acceptance 之前使用；交付可能高风险或用户要求独立审查时，以及 Advisor 审查返回发现时，也使用。"
---

# Codex Advisor 编排

## 负责任务

你自己实现主干，包括调试与修正，并保留用户的模型与 reasoning effort。在用户已授权的目标、范围、保留决定、验收条件和资源限额内，选择拆解与顺序。不要为了让任务更容易而改动这些边界。调查与当前代码的不符之处，为用户拥有的变更寻求决议，并继续处理不受影响的独立工作。

两个原生入口提供帮助：

- `ca_explorer` 返回只读证据。用于范围大、可拆成独立并行部分、或只需要结论的阅读。
- `ca_advisor` 以你自己的模型与强度，对交付做 independent acceptance。

## 按事件读取参考

- 派发任一入口之前：读 [operations.md](references/operations.md)。
- independent acceptance 之前，以及 Advisor 审查返回时：读 [independent-acceptance.md](references/independent-acceptance.md)。

## 派发 Explorer

把下面的包放进派发的 `message`：

~~~text
QUESTION
<具体的来源问题、定义、调用方或要追踪的行为。>

SCOPE
<工作区绝对路径、来源边界、排除项和已知约束。>
~~~

自己核对它的引用。否定性搜索只在已检查的范围内证明不存在。证据不足时，自己调查，或再派一个 Explorer。探索既不是实现，也不是 independent acceptance。

## 验收实际交付物

亲自检查全部实际改动，包括新文件和修正。确认测试能因预期的需求而失败，确认证据描述的是当前交付物。报告、虚假的完成声明、跳过的必要检查或缺失的运行时证据，都不能证明成功。

primary 检查是你拥有并确认的检查。由你自己运行；不写任何东西的检查可以交给 Explorer。记录执行者、范围、命令、退出状态、输出位置和未验证项。共享高成本准备的检查合并运行，前提是失败仍可定位；后续工作依赖其结果之处，保留真实检查。相关代码、产物、检查、输入和环境仍支持某个结果时，复用该结果。新会话本身不是重跑检查的理由；依赖变化、证据缺口、无法解释的失败或已识别的风险才是。

普通的多步骤工作可以在 primary 检查后完成。步骤数、文件数或模型本身都不要求 independent acceptance。

## 在决策点咨询

过程咨询是 `codex_advisor` MCP 服务器的 `process_consultation` 工具，以 `{}` 调用。它不接受请求包、摘要、提示、路径或拨盘。它自动携带你当前的有效上下文，包括未完成的回合和压缩后的有效历史。咨询者以你的模型与强度运行，不带工具，返回恰好一个 plan、correction 或 stop signal，并附宿主记录的模型与强度。`stop` 是成功结果：按建议停止并上报。只有成功结果才算咨询。失败的咨询返回明确的失败，绝不伪造建议；在下一条可见回复里说明失败，不要把它当作建议。

交互 primary 在会话开始时收到姿态块与 adoption 块，并严格遵循。没有这两块的会话，例如由 `codex exec` 启动的车道或原生入口，不调用过程咨询。咨询不授予授权，也不替代事实核查或 independent acceptance。
