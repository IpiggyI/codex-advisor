# 07：发布 0.4.0

**要构建的内容：** 一个可安装的 `0.4.0`：版本字段、插件描述、README、插件维护规程与版本说明书都描述两个入口、无档位、无 Architect 模式；两侧安装后检查通过。推送与两侧更新在椰椰当次授权之后进行。

**Blocked by:** 02、06

**Status:** ready-for-agent

## 开始前必读

- 规格 §实施决定「词汇表、ADR、镜像与发布」、§范围之外。
- 仓库规则里「Version manual」「Plugin release & local update」两节，以及版本说明书的维护规程。
- `docs/releases/0.3.13.html`（上一版说明书，视觉体系的基准）。

## 验收

- [x] 插件清单的版本为 `0.4.0`；描述与关键词不再提 17 个入口、三档、worker 与 Architect 模式。
- [x] README 改为两个入口与新的派发、验收、咨询说明；插件维护规程删除 17 个入口、段位与 Architect 模式的描述。
- [x] 新增 `0.4.0` 版本说明书：本版说明与相对 `0.3.13` 的差异，写明破坏性变更（旧入口名、`Route:` 行、Architect 模式）与两侧手动清理旧入口的步骤；`tests/test_version_manual.py` 通过。
- [ ] 全部测试通过：`tests/verify.sh`、`tests/verify-hooks.py`、`tests/verify-routing.py`、`tests/verify-routing-host.py`、咨询相关测试、`tests/test_context_budget.py`、`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py`、`tests/test_version_manual.py`。
- [ ] 提交与推送到 `origin` 前取得椰椰当次授权。
- [ ] 推送后在 WSL 与 Windows 两侧：`codex plugin marketplace upgrade codex-advisor`、重装 `codex-advisor@codex-advisor`、运行配套安装器、用 `install-agents.sh --check` 核对；结果写进验收记录。
- [ ] `hooks.json` 若有变化，请椰椰在两侧新会话里用 `/hooks` 重新审查；未审查前记为未验证。
- [ ] 两侧全局 `~/.codex/AGENTS.md` 里以 Architect 模式为触发条件的文字：列出需要的改动，经椰椰当次授权后再改。

## Comments

本地部分已完成，记录见 [`acceptance.md` §07](../acceptance.md#07-发布-040)。

- 清单、README 与说明书已改为两个入口；插件维护规程在 05 与 06 中已改完，本票扫描后没有残留。
- 确定性检查全部通过；`verify-routing-host.py` 需要椰椰当次授权后在最终状态上重跑，所以「全部测试通过」一项暂不勾选。
- `hooks.json` 自 0.3.13 起没有变化。新版本装在新的缓存目录，信任能否沿用没有记录证明（0.3.10 的验收记为未验证），所以安装后仍请椰椰在两侧新会话里查看 `/hooks`；查看之前，钩子运行记为未验证。
- 推送、两侧更新与两侧全局 `AGENTS.md` 的改写等待椰椰授权。
