# SL651 水文规约工具包 文档地图

> 用途：回答“某类文档该放哪、谁维护、什么时候更新”。新文档先登记本表再创建，找不到类别的先加到第 6 节“待分类”。
> 关联：[README](../README.md)、[AGENTS](../AGENTS.md)、[HANDOVER](../HANDOVER.md)、[CONTRACTS](../CONTRACTS.md)、[治理写作约定](../../yiAgent/docs/_meta/写作约定.md)
> 维护：主会话｜更新：`2026-12-13`

## 1. 唯一位置约定

| 文档类型 | 唯一位置 | 维护者 | 更新时机 | 检查方式 |
|---|---|---|---|---|
| 项目说明书（是什么/怎么跑） | `README.md`（仓根） | 主会话 | 能力、启动命令、目录、已知限制变化 | `../yiAgent/scripts/audit_projects.py` |
| 规格 SSOT（协议/架构/接口） | `sl651-toolkit/docs/project.md` | 主会话 | 协议能力、帧结构、功能码、要素表变化 | 审计会话人工核对 |
| 工具包使用文档 | `sl651-toolkit/README.md` | 主会话 | 用法/API 变化 | 审计抽查 |
| 交接文档 | `HANDOVER.md`（仓根） | 主会话 | 每次会话结束 | `../yiAgent/scripts/check_handover.py` 五段检查 |
| 变更日志 | `CHANGELOG.md`（仓根） | 主会话 | 每个可感知变化 | `../yiAgent/scripts/check_drift.py` |
| 对外契约 | `CONTRACTS.md`（仓根） | 主会话 | 接口/格式/不变量变化 | `check_drift.py` + 审计 |
| Agent 准则 | `AGENTS.md`（仓根） | 主会话 | 纪律/流程变化 | `audit_projects.py` |
| 版本号 | `VERSION`（仓根） | 主会话 | 发版/升位时 | `check_drift.py` 版本比对 |
| 本地门禁脚本 | `scripts/check.sh` | 主会话 | CI 命令变化 | `check_test_gate.py --run` |
| 审计报告（项目自审计） | `sl651-toolkit/audit/`（只追加） | 审计会话 | 每轮代码审计 | 只追加，不改旧报告 |
| 审计报告（治理侧 L2） | `../../yiAgent/reports/audits/`（治理仓，只读） | 治理审计会话 | 每轮治理审计 | 只读 |
| 审计回执（治理侧整改/自服务治理） | `audit/<轮次>/AUDIT-RECEIPT.md`（历史 `audit/r01/`；本轮 `audit/review-1213/`） | 被审计方（主会话） | 每轮整改后 | 治理侧复验 |
| 修复计划/报告 | `sl651-toolkit/docs/fix_plan_*.md`、`fix_report_*.md` | 主会话/修复会话 | 每轮修复 | 与 audit 报告交叉核对 |
| 历史交接快照 | `sl651-toolkit/docs/handoff_{main,test,audit}.md` | 历史会话（已收编） | 不再更新（冻结） | 顶部有收编指针；现行交接见 `HANDOVER.md` |
| 示例报文/配置 | `sl651-toolkit/examples/` | 主会话 | 语料补充/脱敏 | 测试使用；不得含真实个人信息 |
| 本地可选规约 PDF | `行业规范/`（不入库） | 业主本机 | 按需 | `.gitignore` 已排除；fresh clone 不存在 |
| 中间产物/草稿 | 不入 git（临时目录） | 编码会话 | 随时 | `.gitignore` 是否覆盖 |

> **禁止**：同一事实在两处定义（SSOT 违规）；把规范条款塞进 README；把设计草稿留在仓库根目录。

## 2. 目录结构

```text
docs/
└── README.md          # 本文件：文档地图（唯一位置约定 + 活文档索引）
```

> 本仓为 monorepo：主体开发文档在 `sl651-toolkit/docs/`、历史审计在 `sl651-toolkit/audit/`、治理整改回执在仓根 `audit/r01/`；仓根 `docs/` 只放本地图，不重复登记正文。

## 3. 命名规则

- 根级约定文件用固定大写名：`README.md`、`AGENTS.md`、`HANDOVER.md`、`CHANGELOG.md`、`CONTRACTS.md`、`VERSION`。
- 规格/指南：`NN-中文标题.md`（仓根 docs/ 预留，编号只增不复用）；工具包既有文档沿用 `project.md`、`handoff_*.md`、`fix_*_vX.Y.Z.md`。
- 审计报告：`audit_report_vX.Y.md`、`audit_review_vX.Y.md`、`self_audit_vX.Y.Z.md`、`acceptance_vX.Y.Z.md`（`sl651-toolkit/audit/`，只追加）。
- 回执：`audit/<轮次>/AUDIT-RECEIPT.md`（治理批次/自服务轮次，每轮一份；历史 `audit/r01/`、本轮 `audit/review-1213/`；历史 `rNN` 不覆盖）。
- 中文正文；代码、命令、字段名、文件名保留英文。
- 禁止：`新建文档.md`、`未命名.md`、`最终版.md`、`copy of ...` 这类名字。

## 4. 活文档索引（当前有效文档清单）

| # | 文档 | 路径 | 状态 | 最后更新 | 负责人 | 说明 |
|---|---|---|---|---|---|---|
| 1 | 项目入口 README | `README.md` | 生效 | 2026-12-02 | 主会话 | 九段式：定位/能力/快速开始/目录/文档地图/测试/限制/许可 |
| 2 | Agent 准则 | `AGENTS.md` | 生效 | 2026-12-13 | 主会话 | 必读顺序、硬纪律、自主推进、禁止事项（v1.1 补文档头版本号） |
| 3 | 交接文档 | `HANDOVER.md` | 生效 | 2026-12-13 | 主会话 | 五段 + known_gaps；audit-round=`review-1213` |
| 4 | 变更日志 | `CHANGELOG.md` | 生效 | 2026-12-13 | 主会话 | 自 v1.5.1 接基线；W1/review-1213 条目在 [未发布] |
| 5 | 对外契约 | `CONTRACTS.md` | 生效 | 2026-12-01 | 主会话 | API/CLI/Web 契约、不变量、失败模式、已知限制 |
| 6 | 版本唯一源 | `VERSION` | 生效 | 2026-12-02 | 主会话 | 单行版本号（当前 `1.7.0`）；其余文档只写指针 |
| 7 | 文档地图 | `docs/README.md` | 生效 | 2026-12-13 | 主会话 | 本文件 |
| 8 | 本地门禁 | `scripts/check.sh` | 生效 | 2026-12-01 | 主会话 | 复用 CI 命令跑 12 套件；`bash scripts/check.sh` |
| 9 | CI 配置 | `.github/workflows/ci.yml` | 生效 | 2026-11-22 | 主会话 | GitHub Actions，Python 3.10/3.11/3.12 |
| 10 | 协议规格 SSOT | `sl651-toolkit/docs/project.md` | 生效 | 2026-11-05 | 主会话 | 帧结构/功能码/要素/编解码/测试清单/Roadmap |
| 11 | 工具包 README | `sl651-toolkit/README.md` | 生效 | 2026-11-22 | 主会话 | CLI/API/模拟器/测试/版本历史（详细用法） |
| 12 | 交接（main，已收编） | `sl651-toolkit/docs/handoff_main.md` | 定版（历史快照） | 2026-11-05 | 历史会话 | 顶部收编指针；现行交接见 `HANDOVER.md` |
| 13 | 交接（test，已收编） | `sl651-toolkit/docs/handoff_test.md` | 定版（历史快照） | 2026-07-01 | 历史会话 | 测试角色交接，保留原文 |
| 14 | 交接（audit，已收编） | `sl651-toolkit/docs/handoff_audit.md` | 定版（历史快照） | 2026-07-01 | 历史会话 | 审计角色方法论，保留原文 |
| 15 | 修复计划 v1.4.0 | `sl651-toolkit/docs/fix_plan_v1.4.0.md` | 定版 | 2026-11-02 | 历史会话 | 审计 v2.5/v2.6 修复计划 |
| 16 | 修复计划 v1.4.2 | `sl651-toolkit/docs/fix_plan_v1.4.2.md` | 定版 | 2026-11-03 | 历史会话 | 审计 v2.7 修复计划 |
| 17 | 修复报告 v1.4.0~v1.7.0 | `sl651-toolkit/docs/fix_report_v*.md`（7 份） | 定版 | 2026-12-02 | 历史会话 | 各轮修复闭环记录（v1.6.0/v1.7.0 见 20c/20d） |
| 18 | 审计历史（含 v3.2/复核 v3.3） | `sl651-toolkit/audit/`（33 份） | 只追加 | 2026-12-02 | 审计会话 | 目录级登记；索引见 `sl651-toolkit/audit/audit_index.md` |
| 19 | 审计索引 | `sl651-toolkit/audit/audit_index.md` | 生效 | 2026-12-01 | 审计会话 | 各轮报告索引（v3.2 已追加） |
| 20 | Gen3 自审计 v3.2 | `sl651-toolkit/audit/audit_report_v3.2.md` | 定版（部分闭环） | 2026-12-01 | 审计会话（自审计） | v1.6.0/v1.7.0 已修 19 项（含 F-13/F-23），剩余见 HANDOVER known_gaps |
| 20b | 三代报告复核/抗辩 | `sl651-toolkit/audit/audit_review_v3.3.md` | 生效 | 2026-12-02 | 修复会话 | 37 条去重判定与 v1.6.0 修复输入 |
| 20c | 修复报告 v1.6.0 | `sl651-toolkit/docs/fix_report_v1.6.0.md` | 生效 | 2026-12-02 | 修复会话 | Batch 1 修复清单/证据/兼容性说明 |
| 20d | 修复报告 v1.7.0 | `sl651-toolkit/docs/fix_report_v1.7.0.md` | 生效 | 2026-12-02 | 修复会话 | Batch 2：F-13 重组歧义 + F-23 下行解码 + F-21 CRC 语义 |
| 21 | 模块文档 | `sl651-toolkit/{sl651,sl427,simulator,tools,web}/README.md` | 生效 | 2026-11-22 | 模块开发者 | 各模块 API/参数说明 |
| 22 | 示例语料 | `sl651-toolkit/examples/`（5 份） | 生效 | 2026-11-22 | 主会话 | 福建 23 条/北京 25 条/基础示例/多站 YAML |
| 23 | 治理整改回执 | `audit/r01/AUDIT-RECEIPT.md` | 生效 | 2026-12-01 | 主会话 | 首轮审计（`SL651-2026-12-01.md`）整改回执 |
| 24 | 许可证 | `LICENSE` | 生效 | 2026-07-01 | 业主 | Apache-2.0（版权行仍为模板占位，见 v3.2 D-4，未在 W1 修改） |
| 25 | review-1213 自审回执 | `audit/review-1213/AUDIT-RECEIPT.md` | 生效 | 2026-12-13 | 主会话 | 存量项目自服务治理（自审，不替代 L2）；问题 A-01~A-07 |

## 5. 新文档放哪（决策流程）

1. 先查第 1 节表格——属于已定义类型 → 放唯一位置，不新建目录。
2. 不属于任何类型 → 在本表“待分类”登记，同时问主会话；不得自己发明目录。
3. 一次性分析/草稿 → 放工作区外临时目录，不入 git；结论成熟后转成规范或报告。
4. 被取代的旧文档 → 原位加“已收编/已废弃”指针（不删正文），保留历史可追溯。
5. 新增文档后：更新本表 + [CHANGELOG](../CHANGELOG.md) + 相关文档的交叉引用。

## 6. 待分类（新类型先登记在这里）

| 文档 | 提议位置 | 理由 | 登记日期 | 主会话结论 |
|---|---|---|---|---|
| 无 | — | — | — | — |

## 7. 文档健康度

- 断链检查：`python3 ../../yiAgent/scripts/check_links.py --root .`（在仓根执行）
- 版本/路径漂移：`python3 ../../yiAgent/scripts/check_drift.py --projects SL651`
- 文档体量/交接完整性：`python3 ../../yiAgent/scripts/check_handover.py --projects SL651`
- 项目自服务自检：`python3 ../../yiAgent/scripts/project_selfcheck.py --project SL651 --json`（已知：`check_secrets` 因 SEC-01 误报 FAIL，见回执 A-02）
- 过期文档：每季度扫一遍 `sl651-toolkit/docs/` 中超过两个版本未更新的文档，确认是否已定版/废弃；历史审计报告永不改写。
