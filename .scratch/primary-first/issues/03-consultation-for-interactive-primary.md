# 03：过程咨询只服务交互主代理

**要构建的内容：** 交互主代理在会话开始时收到一段精简姿态，并用自己的型号与强度得到咨询结果；车道与子线程既不被注入姿态，入口说明里也没有姿态；子线程调用过程咨询时得到明确失败。

**Blocked by:** 01

**Status:** resolved

## 开始前必读

- 规格 §实施决定「咨询姿态（`SessionStart`）」「过程咨询」、§测试决定的接缝一与接缝二。
- 01 的咨询冒烟结论。

## 验收

- [x] `SessionStart`：会话来源为 `exec` 或子线程时不输出姿态；交互主代理只收到精简姿态加采纳段；姿态选择不再读路由配置。用例走 `hooks.json` 的原样命令。
- [x] 标准姿态文本删除完整姿态；所有入口模板及其中文副本删除姿态块；核对模板姿态副本的测试一并删除。
- [x] 过程咨询的咨询者拨盘等于调用者的型号与强度（强度先按宿主别名归一）；按段位挑选 advisor 拨盘的代码与兜底拨盘删除；路由配置里只服务这两者的内容随之删除，其余留给 05。
- [x] 带入口身份的调用者得到明确失败，原因写明过程咨询只服务主代理；原有 worker 与 explorer 的分支删除。
- [x] 车道里的调用不在服务端另行拦截；请求轨迹核对不改。
- [x] 咨询服务的用例：主代理调用时咨询者拨盘等于主代理拨盘；子线程调用得到明确失败；删除段位相关用例。每个用例在意图出错时会失败。
- [x] 中文副本同步；`tests/verify.sh`、`tests/verify-hooks.py`、`tests/verify-routing.py`、咨询相关测试、`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py` 全部通过。

## Comments

已完成，独立验收按批准的计划与 05 合并进行，尚未通过前本票的验收仍待定。

- `SessionStart`：会话头的 `source` 为 `exec`、子线程、或事件带入口身份时不输出；交互主代理在任何型号下都收到精简姿态加采纳段；不读路由配置。用例走 `hooks.json` 原样命令；去掉 `exec` 判断的变异会让用例失败。
- 标准姿态只剩 `reduced` 与 `adoption` 两块；11 个非 advisor 入口及其中文副本删除姿态段；`tests/verify.sh` 的姿态一致性核对换成「任何入口与副本都不带姿态段」的检查，带一个反例。
- 采纳段原有「推理缺陷时比较型号、不同则先 reconcile」一句：咨询者恒用调用者型号后，这条分支永远不触发，规则恒为直接拒绝。本票删去这条分支，并在 ADR 0013 与 `CONTEXT.md` 里退役 reconcile call。这与规格「改写 Reconcile call 条目」的字面不同，理由是改写后没有任何姿态文本再用到它。
- 咨询者拨盘等于调用者拨盘（`ultra` 归一为 `xhigh`）；带入口身份的调用者在 route 步得到 `serves only the primary` 的明确失败，不进入执行；`advisor_dial`、段位读取与兜底拨盘删除；路由配置删去「Consultation mapping」一节（两份副本）。段位表留给 05。
- 测试：路由用例改为六个调用者拨盘与一个目录外型号；三个入口身份用例；段位用例删除；委派历史用例改为主代理收到代理消息。夹具默认调用者从目录外的 `gpt-6-sol[high]` 改为 `gpt-6.2-sol[xhigh]`，保持原有期望拨盘；替身目录加入 `gpt-6.3-astra` 与 `gpt-6-luna`。两项变异（放行入口身份、固定咨询者拨盘）各让对应用例失败。
- 通过：`verify.sh`、`verify-hooks.py`、`verify-routing.py`、八个咨询测试文件、`test_shipped_wording.py` 67/67、`test_zh_mirror.py` 41/41。未运行：`verify-routing-host.py` 需要椰椰授权一次性主目录里的钩子信任绕过，它在 05 的清单里。
- 同批修正被证伪的文档：`docs/agents/plugin-maintenance.md` 的 `SessionStart`、安装组检查、咨询者拨盘与调整路由值四处。留给后续工单：`SKILL.md` 三处提到咨询映射（04）；README 的咨询与姿态一节（07）。
