# SL651 审计回执 — 2026-12-01

> 回执ID：`RCPT-SL651-20261201-01`｜对应报告：`/Users/wainshine/Workman/yiAgent/reports/audits/SL651-2026-12-01.md`（报告ID `AUDIT-SL651-2026-12-01-r01`）
> 审计轮次：`1`｜整改执行：W1 规范化整改会话（DSH）｜回执提交：`2026-12-01`｜复验状态：待复验
> 整改基线：`ef6ec395bc76ce2ff3e3c028ea4b30a71144bd6f`（报告 §1 审计对象 commit）｜当前 HEAD：`4bc5982412966fa75e97e09bf154769cdfb6a10c`（回执提交前；回执提交后以 `git rev-parse HEAD` 为准）

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 10 | 首轮报告 §4：P0=1、P1=1、P2=8 |
| 已闭环 | 9 | 逐条见第 2 节 |
| 部分完成 | 1 | `P0-D7-01`：工作区已脱敏；**历史提交清理**属破坏性操作，待业主批准（见第 4 节） |
| 未整改 | 0 | — |
| 申请豁免 | 0 | P0 为 L0 红线不可豁免；P2 已全部整改，不申请豁免 |

一句话结论：报告 10 项中 9 项闭环、1 项（`P0-D7-01`）完成工作区脱敏而历史清理待业主批准；治理侧 audit/handover/drift/test_gate 均为 0 fail（实达档 B），本地门禁实跑 exit 0；Gen3 自审计 P0×8/P1×8 不属本次治理报告问题表，按批次要求承接于 `HANDOVER.md` 的 `known_gaps`，**未冒充闭环**。

## 2. 问题闭环明细

> 问题ID 与首轮报告 §4 完全一致，未新增/合并编号；`P0-D7-01` 的“工作区闭环/历史待批”拆开声明。

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自查结论 |
|---|---|---|---|---|---|---|---|
| `P0-D7-01` | P0 | 5 个跟踪文件 7 处 11 位手机号替换为占位示例号并在同行标注“占位示例号”；测试夹具保持 11 位 BCD 与断言口径不变 | `sl651-toolkit/sl651/encoder.py:75`；`sl651-toolkit/tests/test_protocol_contracts.py:117,120,126`；`sl651-toolkit/audit/acceptance_v1.4.0.md:28`；`sl651-toolkit/audit/audit_report_v2.6.md:88,157,235`；`sl651-toolkit/docs/fix_plan_v1.4.0.md:447` | `1d6ff8c` | `python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high --json` | 工作区 SEC-07 计数=0（SEC-09=18 为误报）；历史扫描 SEC-07 仍命中（本次实测 7 项，待批清理） | 部分完成（工作区已闭环；历史清理待业主批准） |
| `P1-D10-01` | P1 | 未跟踪的 Gen3 自审计报告原样入库；P0×8/P1×8 逐条承接进 `known_gaps`（注明自审计、非独立、未复验、阻断发版） | `sl651-toolkit/audit/audit_report_v3.2.md`（77,682B 原样）；`HANDOVER.md`；`sl651-toolkit/audit/audit_index.md` | `68ff02d`、`0942685`、`4bc5982` | `git ls-files sl651-toolkit/audit/audit_report_v3.2.md`；`grep -c known_gaps HANDOVER.md` | 报告已跟踪入库；HANDOVER `known_gaps` 含 P0×8/P1×8 与“阻断发版” | 已闭环 |
| `P2-D1-01` | P2 | 按 AGENTS 模板建 T2/B 裁剪版：定位、无登记上下游、必读顺序、硬纪律、自主推进、禁止、命令；无死链 | `AGENTS.md` | `0942685` | `python3 ../yiAgent/scripts/audit_projects.py --projects SL651 --no-write --skip-size --fail-on none` | 问题 0 项（P0=0 P1=0 P2=0 P3=0） | 已闭环 |
| `P2-D1-02` | P2 | 建五段式 `HANDOVER.md`（状态快照/待办/决策与坑/验证命令/下一步第一个动作）+ `session_type`/`goal`/`known_gaps`/`audit_round`/`audit_baseline`；历史 handoff 三份顶部加收编指针（原文不搬移不改写） | `HANDOVER.md`；`sl651-toolkit/docs/handoff_main.md`、`handoff_test.md`、`handoff_audit.md`（仅加行） | `0942685`、`4bc5982` | `python3 ../yiAgent/scripts/check_handover.py --projects SL651` | 不合格 0（✅ SL651） | 已闭环 |
| `P2-D1-03` | P2 | 建 `CHANGELOG.md`：从 `[1.5.1] - 2026-11-22` 接基线（摘要自工具包 README §五）+ `[未发布]` 记本次文档/门禁/隐私整改；每条带验证命令；`audit_index.md` 追加 v3.2 行（只加不改历史行） | `CHANGELOG.md`；`sl651-toolkit/audit/audit_index.md` | `0942685`、`4bc5982` | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 漂移 0 项 | 已闭环 |
| `P2-D1-04` | P2 | 建仓根 `docs/README.md` 文档地图：唯一位置约定 + 活文档索引（根文档、toolkit docs/audit、回执、示例）；不搬移/不改写既有文档 | `docs/README.md` | `0942685` | `python3 ../yiAgent/scripts/check_links.py --root /Users/wainshine/Workman/SL651` | 55 个 md / 56 条链接，无断链 | 已闭环 |
| `P2-D6-01` | P2 | 建 `CONTRACTS.md`：输入/输出/不变量（帧结构、CRC16-MODBUS、CRC8、BCD、132 键要素表、12 位状态位、异常契约、默认脱敏）/格式版本/兼容承诺/失败模式/样例/变更记录；已知限制引 Gen3 v3.2，不复制错误 ✅ 矩阵 | `CONTRACTS.md` | `0942685` | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 漂移 0 项（CONTRACTS 七项必备内容齐全） | 已闭环 |
| `P2-D8-01` | P2 | 建仓根 `VERSION=1.5.1`（唯一源）；根 README 状态行与 3 处工具包文档版本改指针；包内 `__version__` 未改代码，在 CONTRACTS/HANDOVER 注明同步约束 | `VERSION`；`README.md`；`sl651-toolkit/README.md`；`sl651-toolkit/docs/project.md`；`sl651-toolkit/docs/handoff_main.md` | `0942685`、`4bc5982` | `cat VERSION`；`python3 ../yiAgent/scripts/check_drift.py --projects SL651` | `1.5.1`；漂移 0 项（无版本副本漂移） | 已闭环 |
| `P2-D5-01` | P2 | 建 `scripts/check.sh`（`set -euo pipefail`，自定位到 `sl651-toolkit` 执行 `python3 -B tests/run_all.py`，退出码透传，`chmod +x`）并实跑 | `scripts/check.sh` | `a718959` | `bash scripts/check.sh; echo "check_exit=$?"` | `check_exit=0`，末行 `12/12 个套件全部通过`；`check_test_gate --run` pass | 已闭环 |
| `P2-D1-05` | P2 | 根 README 九段重写：移除根级目录树中不入库的 `行业规范/`（改在“已知限制”说明为本地可选目录）；套件计数 10→12、测试入口统一 `run_all.py`、状态行版本改指针 | `README.md` | `4bc5982` | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 漂移 0 项（此前 README.md:31 的 `行业规范/` 漂移已消失） | 已闭环 |

**附注（报告 §4 之外、本轮顺带整改，不占正式问题编号）**：`.gitignore` 原“未见 .env/凭据忽略规则”（`audit_projects` gitignore warn / GIT-01）已追加 `.env*`、`*.pem`、`*.key`、凭据类 JSON、私钥等规则（commit `a718959`），现 `audit_projects` 该检查 pass。

## 3. 逐条证据

> 环境：本机 Python 3.14.2（pytest 9.1.0）；治理仓脚本版本以运行输出为准。时间均为 2026-12-01（Asia/Shanghai）。

### P0-D7-01（隐私：手机号占位化）

- **原问题与证据**（引报告 §4）：`check_secrets --path ... --fail-on none` → high×25，其中 SEC-07×7 分布在 5 个跟踪文件；`--history` 含同批号码，已推送。
- **整改后证据**：

```text
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high --json
输出：files_scanned=104；SEC-07 = 0；SEC-09 = 18（误报，见第 4 节）；进程 exit=1（因 SEC-09 为 high）
时间：2026-12-01 23:43
```

- **历史扫描**（未清理，属待批项）：

```text
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --history --fail-on none --json
输出：SEC-07 = 7（历史提交 diff 命中）、SEC-09 = 44；exit=0
时间：2026-12-01 23:43
```

- **回归测试**：`python3 -m pytest -q tests` → `185 passed in 3.63s`；`bash scripts/check.sh` → `12/12 个套件全部通过`（`test_a_pad_bcd` 11 位 BCD 口径不变）。
- **关联变更**：CHANGELOG `[未发布] → 安全`；CONTRACTS 无变化（不改行为）。

### P1-D10-01（Gen3 报告入库与承接）

- **原问题与证据**（引报告 §4）：`git status --porcelain` → `?? sl651-toolkit/audit/audit_report_v3.2.md`；tracked 树无 v3.2 引用。
- **整改后证据**：

```text
命令：git ls-files sl651-toolkit/audit/audit_report_v3.2.md；grep -n "known_gaps" HANDOVER.md | head -3
输出：sl651-toolkit/audit/audit_report_v3.2.md
      HANDOVER.md 含 known_gaps 字段与 P0×8/P1×8 清单（F-25/F-01/F-10/F-11/F-12/F-13/F-27/S-1 等）
时间：2026-12-01 23:43
```

- **回归测试**：报告内容未改（`git show --stat 68ff02d` 仅新增 1 文件）；`check_handover.py` 0 不合格。
- **关联变更**：CHANGELOG `新增` 条目；HANDOVER 第 2 节 P0/P1 待办。

### P2-D1-01 / P2-D1-02 / P2-D1-03 / P2-D1-04 / P2-D6-01 / P2-D8-01（B 档文档包与版本源）

- **原问题与证据**（引报告 §4 + `SL651-audit.json`）：缺 AGENTS/HANDOVER/CHANGELOG/CONTRACTS/docs 地图、无版本唯一源；报告 §5 #4 机器体检问题 6 项。
- **整改后证据**：

```text
命令：python3 scripts/audit_projects.py --projects SL651 --no-write --skip-size --fail-on none
输出：完成：1 个项目｜问题 0 项（P0=0 P1=0 P2=0 P3=0）；实达档 B / 期望档 B（--json-out 读取）
时间：2026-12-01 23:43
```

```text
命令：python3 scripts/check_handover.py --projects SL651
输出：check_handover 1.0.0｜项目 1｜不合格 0；✅ SL651
时间：2026-12-01 23:43
```

```text
命令：python3 scripts/check_drift.py --projects SL651
输出：check_drift 1.1.0｜项目 1 个｜漂移 0 项；✅ 未发现文档漂移
时间：2026-12-01 23:43
```

```text
命令：cat VERSION
输出：1.5.1
时间：2026-12-01 23:43
```

- **回归测试**：`check_links.py --root /Users/wainshine/Workman/SL651` → 55 个 markdown / 56 条相对链接，无断链；`check_handover.py` 五段与必填字段全过。
- **关联变更**：CHANGELOG `[未发布] → 新增/变更`；docs/README 活文档索引登记全部新文档。

### P2-D5-01（本地门禁）

- **原问题与证据**（引报告 §4）：`SL651-testgate.txt` → 未发现 `make ci`/`scripts/check.sh`/package.json 的 ci|test 脚本。
- **整改后证据**：

```text
命令：bash scripts/check.sh; echo "check_exit=$?"
输出：结果: 12/12 个套件全部通过
      check_exit=0
时间：2026-12-01 23:43
```

```text
命令：python3 scripts/check_test_gate.py --projects SL651 --run
输出：SL651: bash scripts/check.sh → exit 0（结果: 12/12 个套件全部通过 / ... TCP 连接 127.0.0.1:1 失败: Connection refused）
时间：2026-12-01 23:43
```

- **回归测试**：脚本以 `git ls-files -s` 确认为 `100755`；`set -euo pipefail` 已生效。
- **关联变更**：CHANGELOG `新增`；AGENTS/HANDOVER 第 4 节写“改完必跑”。

### P2-D1-05（README 漂移）

- **原问题与证据**（引报告 §4）：`SL651-drift.txt` → README.md:31 目录结构提到仓库根目录项 `行业规范/`，但该目录不入库、fresh clone 不存在。
- **整改后证据**：

```text
命令：python3 scripts/check_drift.py --projects SL651
输出：漂移 0 项；✅ 未发现文档漂移
时间：2026-12-01 23:43
```

- **回归测试**：根 README 九段齐全（`audit_projects` readme_sections pass）；`行业规范/` 仅在“已知限制”正文说明，不再作为根级树项。
- **关联变更**：CHANGELOG `变更/修复` 条目。

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| `P0-D7-01` | 部分完成 | 工作区已脱敏（SEC-07=0），但**历史提交**（已推送，`origin/main` 含旧值）中的手机号形态字符串仍在 git 历史里；清理属破坏性操作（`git filter-repo` + 强制推送 + 协作者通知），须业主批准 | 业主批准后另开会话执行；HANDOVER 第 2 节 P0 已登记 | 否（L0 不可豁免） |

**范围外承接项（不属本次治理报告 §4，不得视为已闭环）**：

- Gen3 自审计 `sl651-toolkit/audit/audit_report_v3.2.md`：P0×8（1 Critical + 7 High）/ P1×8 未修复。按批次要求仅承接进 `HANDOVER.md` `known_gaps` 并阻断发版；代码修复不在 W1 范围。
- SEC-09 误报 18 处：`check_secrets` 将 `decoder.py`/`simulate_cli.py`/`audit_report_v3.1.md` 等代码或文档中的 `password`/`key` 赋值与函数调用误判为凭据；本轮未改业务代码，未使用 `--fail-on none` 掩盖；建议治理侧调优规则。
- 历史扫描 SEC-07 命中同 `P0-D7-01` 卡点，非新增问题。

## 5. 残留风险与说明

- **未提交改动**：无。收工 `git status --porcelain` 为空；无未跟踪过程文件。
- **环境差异**：本地验证 Python 3.14.2；CI 矩阵 3.10/3.11/3.12，未在 CI 实跑（本轮只读治理检查 + 本地门禁）。CI 无 lint/type/coverage/timeout（Gen3 v3.2 T-03），属范围外。
- **范围外发现（已登记不修）**：
  - `sl651-toolkit/README.md` 首屏“上行/下行全功能编解码”与 Gen3 v3.2 D-2/F-23（SL427 下行仅摘要）不一致；因属 Gen3 文档缺陷且不在 W1 专项清单，未改，已在 `CONTRACTS.md` §8 与 `HANDOVER.md` `known_gaps` 如实标注。
  - `LICENSE` 版权行仍为 Apache 模板占位（v3.2 D-4）；补署名需业主确认，未在 W1 修改。
  - `sl651-toolkit/audit/audit_index.md` 仅追加 v3.2 一行；历史行未改。
- **历史审计留痕**：`sl651-toolkit/audit/` 历史报告只做 `P0-D7-01` 所需的“号码→占位”最小替换（`audit_report_v2.6.md`、`acceptance_v1.4.0.md`、`docs/fix_plan_v1.4.0.md`），未改结论/编号/日期，已在 CHANGELOG 与 commit `1d6ff8c` 注明“隐私脱敏编辑、非结论修订”。
- **未提交/未包含**：不涉及；本轮无发版、无 tag、无 push。

## 6. 验收记录（治理仓 ACCEPTANCE 为准）

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 `P0-D7-01` 修改 | 重新执行 `python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high --json`，核对 SEC-07=0 | 待复验（本轮回执自查通过） |
| 抽查 `P1-D10-01` | `git ls-files sl651-toolkit/audit/audit_report_v3.2.md`；核对 HANDOVER `known_gaps` | 待复验（本轮回执自查通过） |
| 抽查 `P2-D5-01` | `bash scripts/check.sh`；`check_test_gate.py --projects SL651 --run` | 待复验（本轮回执自查 exit 0） |
| 复现证据有效性 | 第 3 节命令均可独立运行；输出与回执一致（2026-12-01 23:43 实测） | 待复验 |
| 是否引入新问题 | `audit_projects.py --projects SL651 --no-write --skip-size --fail-on none` → 问题 0 项；`check_links` 0 断链 | 待复验（本轮 0 新增） |
| 收工状态 | `git status --porcelain` 为空；最后一条提交=本回执 | 待复验（本回执提交后校验） |

- 复验人：治理侧审计会话｜复验日期：待定｜结论：待复验
- 签字：不需要人工 md 签字；验收结论以治理仓 `reports/w1-dispatch/ACCEPTANCE.md` 为准（AUD-27）。
