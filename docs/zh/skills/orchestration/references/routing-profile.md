# 路由配置

原生入口的拨盘锚定于 `gpt-6-luna`。

记法为 `model[a*, b]`。列出的每个强度都可用，`*` 标记默认值。调用方每次派发都传入强度。

- `ca_explorer` gpt-6-luna[xhigh*, max]
- `ca_advisor` 不固定模型与强度。它以 primary 的模型与强度运行；派发时可以调高强度，不能调低。

强度排序：low < medium < high < xhigh < max。

宿主模式按其底层推理强度参与比较：

| 宿主推理设置 | 比较使用的推理强度 |
|---|---|
| `ultra` | `xhigh` |
