# 06：字符上限与散文裁剪

**要构建的内容：** 随包 Markdown 与入口说明有由测试执行的硬性字符上限；新增一份未登记上限的随包 Markdown 时测试失败；现存散文裁剪到上限以内，同一条规则只留在起作用的一处。

**Blocked by:** 05

**Status:** resolved

## 开始前必读

- 规格 §实施决定「散文与字符上限」、§测试决定接缝三。
- ADR 0013 里字符上限的定法。
- `.scratch/sibling-alignment-review/merged.md` 的「待删散文的实证判定」表。

## 验收

- [x] 先新增 `tests/test_context_budget.py`：覆盖每份随包 Markdown 与每个入口模板的 `developer_instructions`，设单文件上限与总上限；未登记的随包 Markdown 直接失败。上限数值只写在这个测试里。
- [x] 上限在本票开始时、裁剪之前定下，记录定值时各文件的实测字符数；之后不按裁剪结果反推放宽。
- [x] 让一个文件临时超限，确认测试失败，再恢复；把这次失败输出写进验收记录。
- [x] 裁剪散文到上限以内：删去只复述钩子检查内容的段落；同一条规则在技能、参考、`CONTEXT.md`、入口模板之间只留一处；写不成代码的判断保留。
- [x] 中文副本同步并满足同样的上限（若测试覆盖副本）；`tests/test_context_budget.py`、`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py`、`tests/verify.sh` 通过。

## Comments

已完成，记录见 [`acceptance.md` §06](../acceptance.md#06-字符上限与散文裁剪)。

- 上限在裁剪前写入测试，之后没有改动。定值时 4 项超限（`SKILL.md`、验收参考、操作参考、合计），裁剪后全部在上限内。
- 测试不覆盖中文副本：副本不随包，不进入运行时上下文。
- 三个标签的定义在 `ca_advisor` 模板与验收参考里各留一份。两处的读者不同：advisor 按模板打标签，主代理按参考定级。删去任何一处，都会让一方没有定义可依。
- `docs/agents/plugin-maintenance.md` 的最终检查清单加入 `test_context_budget.py`，并写明新增随包文件要登记上限、上限不按实测放宽。
