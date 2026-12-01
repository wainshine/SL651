# 审计报告索引

| 报告 | 范围 | 结论 |
|------|------|------|
| `audit_report_v2.9.md` | v1.4.3 diff（v2.8 闭环验收 + 新代码） | v2.8 五项闭环；新增 1 Low（静默截断未外推） |
| `audit_report_v3.0.md` | 全量规约符合性（表33~44/表C.1/表D.1/D.4/福建示例） | 1 高 + 4 中 + 2 低 + 3 提示；v2.9 范围外 |
| `audit_review_v3.0.md` | 对 v3.0 的对抗复核 | 7 项缺陷全部实锤；指出 v3.0 三处报告瑕疵 |
| `audit_report_v3.1.md` | v1.5.0 修复闭环 + 新常量表程序化对照 | v3.0 全部闭环；新增 1 Low（D.1 0x0D 应为 8B）+ 5 Info |
| `self_audit_v1.5.1.md` | v1.5.1 修复方自审计 | 未发现新 Medium/High；自审计修 4 处边界/告警 + 2 处文档 |
| `audit_report_v3.2.md` | 全量工程/架构/运行时/测试假绿审计（Workman 接入批次 Gen3） | **未修复**：1 Critical + 7 High（P0）、8 P1 High；报告已入库，P0/P1 承接于仓库根 `HANDOVER.md` 的 `known_gaps`，发版前必须闭环 |
| `audit_review_v3.3.md` | 三代代码审计报告复核/抗辩 + v1.6.0 修复输入 | 37 条去重：实锤新增 7 / 重复 v3.2 21 / 部分成立 5 / 待复核 4；Batch 1 修复 17 项，详见 `docs/fix_report_v1.6.0.md` |

> 范围说明：v2.9 只覆盖 v1.4.3 改动，不代表规约符合性；v3.0 是规约符合性全量审计；`audit_review_v3.0.md` 是 v3.0 的独立复核。
>
> 修复状态：v3.0 的 M-1~M-5、L-1/L-2、v2.9 L-1、I-1~I-3 已在 v1.5.0 修复；v3.1 的 L-1 与 I-A~I-F 已在 v1.5.1 修复。详见 `docs/fix_report_v1.5.0.md`、`docs/fix_report_v1.5.1.md`；测试 12/12。
