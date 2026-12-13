# SL651 审计回执 — 2026-12-13

> 回执ID：`RCPT-SL651-20261213-01`｜对应报告ID：`none`（业务仓自服务回执；本轮无治理侧审计报告）
> 审计轮次：`review-1213`（自审，不替代 L2）｜整改执行：SL651 主会话（DSH / deepseek-flash）｜回执提交：`2026-12-13`｜复验状态：待复验
> 整改基线：`audit-baseline: 65d6575`（本轮自审起点 commit；上一轮回执 `audit/r01/AUDIT-RECEIPT.md`）｜当前 HEAD：`c523607`（回执提交前；回执提交后以 `git rev-parse --short HEAD` 为准）
> 自检：`python3 /Users/wainshine/Workman/yiAgent/scripts/project_selfcheck.py --project SL651 --json --run-tests` → FAIL（仅 `check_secrets` exit 1，摘要见 §1/§3 A-02）

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 7 | 本轮无治理报告，问题ID为本回执自编号 A-01~A-07（AUD-12 四要素齐全） |
| 已闭环 | 5 | A-03~A-07，逐条见第 2 节 |
| 部分完成 | 2 | A-01（P0 历史清理待业主批准）；A-02（SEC-01 工作区扫描误报待治理侧修规则） |
| 未整改 | 0 | — |
| 申请豁免 | 0 | P0 为 L0 不可豁免；A-02 未申请豁免，按误报分类上报 |

一句话结论：本轮自审 7 项中 5 项闭环、2 项部分完成（A-01 历史疑似真实手机号待业主书面批准后清理；A-02 `check_secrets` 工作区 26 处 high 经逐条核实为误报/已裁定测试假号，需治理侧修规则）；业务门禁 `bash scripts/check.sh` 12/12、`pytest` 206 passed，文档类检查 0 问题；`project_selfcheck` 仅因 A-02 判 FAIL。本回执为自审，不替代 L2 独立审计。

## 2. 问题闭环明细

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自检结论 |
|---|---|---|---|---|---|---|---|
| A-01 | P0 | 承接 r01 `P0-D7-01`：确认工作区无该号、历史 7 处 `1381*****78` 在 `cf0c2d1`/`9134cf5`（`origin/main` 可达）；本轮不做 rewrite，P0 与责任留在 HANDOVER 第 2 节 | `HANDOVER.md` | `c523607` | `python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --history --json` | 历史 70 处 high（46 赋值式 + 24 手机号），其中 7 处为 `1381*****78`（`9134cf5`×6、`cf0c2d1`×1）；工作区该号 0 | 部分完成（历史清理待业主批准） |
| A-02 | P1 | 逐条核实工作区 SEC-01 26 处：19 处为协议密码字段/代码表达式/历史报告代码示例误报，7 处为 r01 占位测试假号 `1380*****00`；不改业务代码、不改历史报告结论，CHANGELOG 中占位号改打码；误报分类与治理修法建议写入 §5 | `CHANGELOG.md`、`HANDOVER.md`、`audit/review-1213/AUDIT-RECEIPT.md` | `c523607` | `python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high` | 26 项 high（19 赋值式 + 7 手机号）；无真实凭据/真实隐私新增 | 部分完成（待治理侧修规则） |
| A-03 | P2 | HANDOVER 刷新五段与轮次/基线：`audit-round=review-1213`、`audit-baseline=65d6575`；状态快照/待办/坑/验证命令同步；新增 SEC-01 误报与 pre-commit 暂存扫描两个坑 | `HANDOVER.md` | `c523607` | `python3 scripts/check_handover.py --projects SL651` | `不合格 0`（`✅ SL651`） | 已闭环 |
| A-04 | P2 | `docs/README.md` 文档地图登记 `audit/review-1213/AUDIT-RECEIPT.md`，回执路径约定从 `audit/r<NN>/` 改为 `audit/<轮次>/`（历史 r01 保留） | `docs/README.md` | `c523607` | `python3 scripts/check_links.py --root /Users/wainshine/Workman/SL651` | 无断链（见 §3） | 已闭环 |
| A-05 | P2 | CHANGELOG `[未发布]` 从空占位改为本轮变更/安全条目；`[1.6.0]` 占位号字面量改打码并加修正说明（该版本未打 tag） | `CHANGELOG.md` | `c523607` | `grep -n "review-1213" CHANGELOG.md` | 命中本轮条目 | 已闭环 |
| A-06 | P3 | `.gitignore` 按治理模板分节补齐系统/编辑器、Python 缓存、凭据常用项（原有数据/凭据规则保留） | `.gitignore` | `c523607` | `git check-ignore -v .DS_Store .pytest_cache/x .env` | 三条均命中对应规则 | 已闭环 |
| A-07 | P3 | AGENTS 文档头补 `v1.1`；自检清单规则号从已并入的 SEC-07/SEC-09 更正为 SEC-01；常用命令补 `project_selfcheck.py` | `AGENTS.md` | `c523607` | `grep -n "SEC-01" AGENTS.md` | 命中 SEC-01 条目 | 已闭环 |

**附注（报告之外、本轮顺带核实，不占问题编号）**：registry 中 SL651 为 `T2/workman/health=fail`；该 `health` 由治理侧维护，本轮不改 registry（结构/tier/监控变更须业主），只在 HANDOVER/回执记录现状。

## 3. 逐条证据

> 环境：本机 Python 3.14.2（pytest 9.1.0）；治理仓按 `machine_profile.py` 本机实际路径 `/Users/wainshine/Workman/yiAgent`（提示词中的 `/Users/wainshine/newAI/yiAgent` 在本机不存在，已按机器档案纠正）。时间均为 2026-12-13（Asia/Shanghai）。

### A-01（历史疑似真实手机号）

- **原问题与证据**（引 r01 回执 + HANDOVER known_gaps）：r01 已将 5 个跟踪文件 7 处 11 位手机号替换为占位示例号，但历史提交仍含原号码，清理属破坏性操作，待业主批准。
- **整改后证据**：

```text
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --history --json
输出：total=70；by_severity high=70；手机号 24（其中 7 处 masked=1381*****78）、赋值式凭据 46
      1381*****78 分布：commit 9134cf5×6、commit cf0c2d1×1；路径 5 个（审计验收/审计报告 v2.6/修复计划/encoder/tests）
命令：git branch -a --contains 9134cf5
输出：* main；remotes/origin/HEAD -> origin/main；remotes/origin/main
时间：2026-12-13 21:55
```

- **回归测试**：本轮未改业务代码/历史，`bash scripts/check.sh` → `12/12 个套件全部通过`；工作区扫描无 `1381*****78` 命中。
- **关联变更**：CHANGELOG `[未发布]` 无该项（未发生代码变更）；HANDOVER 第 2 节 P0 与 `known_gaps` 保留并写明责任人/阻塞。
- **说明**：治理仓 `registry/secrets-history-allowlist.yaml` 的 D-030 例外只覆盖治理仓审计快照中的 `1380*****00` 测试假号，不覆盖本仓历史中的 `1381*****78`；不得据此宣称已闭环。

### A-02（SEC-01 工作区扫描误报）

- **原问题与证据**：`project_selfcheck.py --project SL651 --json` 基线 FAIL（`check_secrets` exit 1，27 high）；`--run-tests` 复跑后为 26 high。
- **逐条分类**（26 处，均无真实凭据）：

```text
19 处「赋值式凭据」误报：
  sl651-toolkit/sl651/decoder.py:78,489,511,709,820,883,987（协议密码字段/局部变量/结果字段）
  sl651-toolkit/tools/simulate_cli.py:199,213,262,298（mqttx/引擎关键字参数与校验表达式）
  sl651-toolkit/tests/test_sl651.py:332（编码器 password 关键字参数）
  sl651-toolkit/audit/audit_report_v2.5.md:183,365、v2.9.md:143、v3.0.md:197,426、v3.1.md:162（历史报告代码示例）
  sl651-toolkit/docs/fix_plan_v1.4.0.md:502（历史修复计划代码示例）
7 处「手机号」= r01 占位测试假号 1380*****00（业主 D-030 同类裁定为非真实隐私）：
  acceptance_v1.4.0.md:28、audit_report_v2.6.md:157,235、fix_plan_v1.4.0.md:447、encoder.py:77、test_protocol_contracts.py:117,120
```

- **整改后证据**：

```text
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high --json
输出：total=26；by_severity high=26；手机号 7 + 赋值式凭据 19
命令：python3 scripts/project_selfcheck.py --project SL651 --json --run-tests
输出：result=FAIL；仅 check_secrets exit 1（summary：check_secrets: 26 项风险（high=26））；其余 audit_projects/check_handover/check_drift/check_test_gate exit 0
时间：2026-12-13 21:55
```

- **回归测试**：`bash scripts/check.sh` → 12/12；`python3 -m pytest -q tests` → 206 passed（本轮未改业务代码，测试不受影响）。
- **关联变更**：CHANGELOG `[未发布]` 安全条目（占位号打码 + 误报分类）；HANDOVER 第 2 节 P1 治理侧修规则待办、第 3.2 节两个坑。
- **治理侧修法建议（只读，改由治理仓执行）**：① 工作区扫描对“同行标注占位示例号/业主裁定号（如 D-030）”增加例外，或提供项目级登记；② 赋值式凭据校验排除 `0x` 十六进制协议字段、`args.*`/`int(...)` 等代码表达式，避免把协议“密码”字段当凭据；③ 同一伞形 SEC-01 下保留 desc 区分隐私/凭据（现状已区分）。

### A-03（HANDOVER 轮次/状态未刷新）

```text
命令：python3 scripts/check_handover.py --projects SL651
输出：check_handover 1.0.0｜项目 1｜外围豁免 0｜不合格 0；✅ SL651
命令：grep -nE "audit[_-](round|baseline)" HANDOVER.md
输出：audit-round：review-1213；audit-baseline：65d6575
时间：2026-12-13 21:54
```

### A-04（文档地图未登记回执）

```text
命令：python3 scripts/check_links.py --root /Users/wainshine/Workman/SL651
输出：扫描 60 个 Markdown 文件，检查 55 条相对链接/锚点；✅ 未发现断链
命令：grep -n "review-1213" docs/README.md
输出：第 22/45/55/56/80 行含本轮回执路径与登记（第 80 行为索引第 25 项）
时间：2026-12-13 21:56
```

### A-05（CHANGELOG 未留痕）

```text
命令：grep -n "review-1213" CHANGELOG.md
输出：第 16/20/21/22/23/24/28/29 行含 [未发布] 本轮条目
时间：2026-12-13 21:56
```

### A-06（.gitignore 模板对齐）

```text
命令：git check-ignore -v .DS_Store .pytest_cache/x 行业规范/a.pdf .env
输出：.DS_Store→.gitignore:5；.pytest_cache/x→.gitignore:20；行业规范/a.pdf→.gitignore:14；.env→.gitignore:39
时间：2026-12-13 21:55
```

### A-07（AGENTS 文档头/规则号）

```text
命令：grep -n "SEC-01" AGENTS.md；sed -n '3p' AGENTS.md
输出：第 88 行含 SEC-01 自检项；第 3 行状态为“生效 v1.1｜...（v1.1 修订：2026-12-13）”
时间：2026-12-13 21:55
```

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| A-01 | 部分完成 | 历史 7 处 `1381*****78` 已推送（`origin/main` 可达），清理需 `git filter-repo` + 强制推送 + 协作者通知，属 GIT-06 破坏性操作，须业主书面批准；本会话未做 rewrite | 业主批准后另开会话；无批准则保持现状并继续阻断发版 | 否（P0 为 L0 不可豁免） |
| A-02 | 部分完成 | `check_secrets.py` 工作区扫描不认占位标注/业主裁定，且赋值式凭据校验把协议密码字段与代码表达式计为 high；治理仓只读，本仓无法在不改业务代码/不改历史报告的前提下清零 | 治理侧修正规则后复跑 `project_selfcheck.py --project SL651` | 否（按误报上报，不申请豁免） |

## 5. 残留风险与说明

- **未提交改动**：本回执与 HANDOVER 计数修正随“回执提交”单独提交；提交后 `git status --porcelain` 为空。本仓不 push（用户本轮边界），提交领先 `origin/main` 的数量以 `git rev-list --count origin/main..HEAD` 为准。
- **环境差异**：本机 Python 3.14.2 验证；CI 矩阵 3.10~3.12 本轮未实跑（无 push/CI 触发），以既有 CI 配置与 `scripts/check.sh` 为准。
- **范围外发现（不在本仓修）**：`registry/projects.yaml` 中 SL651 `health: fail`、`docs_grade: B` 为治理侧台账，本轮只读未改；结构/tier/监控变更按边界须先问业主。
- **治理仓路径**：提示词中的 `/Users/wainshine/newAI/yiAgent` 在本机不存在；按 `machine_profile.py`（machine=workman）实际路径为 `/Users/wainshine/Workman/yiAgent`，所有治理脚本以该路径运行。
- **历史审计报告**：本轮只对 `CHANGELOG` 中占位号字面量做打码（该版本未打 tag），未改 `sl651-toolkit/audit/` 历史报告结论/编号/日期；A-01 历史号码未清理。
- **L2 边界**：本回执为项目自审/自服务回执，不是独立审计结论，不替代 L2；治理侧可只读抽检并在 `reports/CURRENT.md`/`reports/audits/INDEX.md` 汇总，不代签。

## 6. 验收记录（以治理侧只读复跑为准）

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 A-01 | 重新执行 `check_secrets.py --history --json`，核对 `1381*****78` 7 处仍在历史 | 自审已复核；待 L2/治理侧复验 |
| 抽查 A-02 | 重新执行 `check_secrets.py --fail-on high`，核对 26 处分类 | 自审已复核；待治理侧规则修正后复验 |
| 抽查 A-03/A-04 | `check_handover.py --projects SL651`、`check_links.py --root .` | 自审通过（不合格 0 / 无断链）；待复验 |
| 抽查 A-05~A-07 | `grep`/`git check-ignore` 证据见 §3 | 自审通过；待复验 |
| 复现证据有效性 | 上述命令可独立运行，输出与回执一致（2026-12-13 21:54~21:56 实测） | 待复验 |
| 是否引入新问题 | `audit_projects.py --projects SL651 --no-write --skip-size --fail-on p1` → 问题 0 项（P0/P1/P2=0） | 自审无新增；待复验 |

- 复验人：治理侧只读抽检 / 后续 L2 审计会话（待开）｜复验日期：待定｜结论：待复验（自审不替代 L2）
- 签字：不需要人工 md 签字；验收结论以治理仓 `reports/CURRENT.md` 与 `reports/audits/INDEX.md` 为准（AUD-27）。
