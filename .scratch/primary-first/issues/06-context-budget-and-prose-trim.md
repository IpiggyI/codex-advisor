# 06：字符上限与散文裁剪

**要构建的内容：** 随包 Markdown 与入口说明有由测试执行的硬性字符上限；新增一份未登记上限的随包 Markdown 时测试失败；现存散文裁剪到上限以内，同一条规则只留在起作用的一处。

**Blocked by:** 05

**Status:** ready-for-agent

## 开始前必读

- 规格 §实施决定「散文与字符上限」、§测试决定接缝三。
- ADR 0013 里字符上限的定法。
- `.scratch/sibling-alignment-review/merged.md` 的「待删散文的实证判定」表。

## 验收

- [ ] 先新增 `tests/test_context_budget.py`：覆盖每份随包 Markdown 与每个入口模板的 `developer_instructions`，设单文件上限与总上限；未登记的随包 Markdown 直接失败。上限数值只写在这个测试里。
- [ ] 上限在本票开始时、裁剪之前定下，记录定值时各文件的实测字符数；之后不按裁剪结果反推放宽。
- [ ] 让一个文件临时超限，确认测试失败，再恢复；把这次失败输出写进验收记录。
- [ ] 裁剪散文到上限以内：删去只复述钩子检查内容的段落；同一条规则在技能、参考、`CONTEXT.md`、入口模板之间只留一处；写不成代码的判断保留。
- [ ] 中文副本同步并满足同样的上限（若测试覆盖副本）；`tests/test_context_budget.py`、`tests/test_shipped_wording.py`、`tests/test_zh_mirror.py`、`tests/verify.sh` 通过。
