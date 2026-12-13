# SL651 审计回执 — 2026-12-13（2026-12-14 收口更新）

> 回执ID：`RCPT-SL651-20261213-01`｜对应报告ID：`none`（业务仓自服务回执；本轮无治理侧审计报告）
> 审计轮次：`review-1213`（自审，不替代 L2）｜整改执行：SL651 主会话（DSH / deepseek-flash）｜回执提交：`2026-12-13`（收口更新 `2026-12-14`）｜复验状态：待复验
> 整改基线：`audit-baseline: 65d6575`（本轮自审起点；上一轮回执 `audit/r01/AUDIT-RECEIPT.md`）｜本轮收口提交：`5c7aaf0`｜当前 HEAD：本回执更新提交后以 `git rev-parse --short HEAD` 为准
> 自检：`python3 /Users/wainshine/Workman/yiAgent/scripts/project_selfcheck.py --project SL651 --json` → FAIL（仅 `check_secrets` exit 1，26 处 high；`--exclude` 实测无此参数 exit 2，见 A-02）

## 1. 整改总览

| 项 | 数量 | 说明 |
|---|---|---|
| 报告问题总数 | 9 | 本轮无治理报告，问题ID为本回执自编号 A-01~A-09（2026-12-14 新增 A-08/A-09） |
| 已闭环 | 6 | A-03~A-07（首轮）、A-09（收口），逐条见第 2 节 |
| 部分完成 | 2 | A-01（P0 历史 PII 待业主批准）；A-02（SEC-01 误报与排除工具缺口待治理侧） |
| 未整改 | 1 | A-08（13 个 lightweight 历史 tag，待业主决策；本轮未移动/删除） |
| 申请豁免 | 0 | P0 为 L0 不可豁免；A-02 按误报上报不申请豁免 |

一句话结论：本轮自审 9 项中 6 项闭环、2 项部分完成、1 项待业主决策。A-01 历史 `1381*****78`（7 处/5 文件，`cf0c2d1`/`9134cf5`）影响面已列，未删除/轮换/清理，待业主书面批准；A-02 `check_secrets` 工作区 26 处 high 经逐条核实为误报/已裁定测试假号，且 `project_selfcheck` 无 `--exclude`（实测 exit 2），待治理侧修规则/工具；A-08 13 个 lightweight tag 与 VER-12 不符，未动，列决策请求；A-09 本仓 Git 边界已按授权改写。业务门禁 `bash scripts/check.sh` 12/12、`pytest` 206 passed；`project_selfcheck` 仍仅因 A-02 判 FAIL。本回执为自审，不替代 L2。

## 2. 问题闭环明细

| 问题ID | 等级 | 整改动作（改了什么） | 修改文件 | commit | 复现/验证命令 | 实际结果 | 自检结论 |
|---|---|---|---|---|---|---|---|
| A-01 | P0 | 承接 r01 `P0-D7-01`：2026-12-14 复核并登记影响面（入库/可达/权限/工作区），确认工作区无该号、历史 7 处 `1381*****78` 在 `cf0c2d1`/`9134cf5`；不删除、不轮换、不清理历史，责任留在 HANDOVER 第 2 节 | `HANDOVER.md`、`audit/review-1213/AUDIT-RECEIPT.md` | `5c7aaf0`（首轮 `c523607`） | `python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --history --json`；`git merge-base --is-ancestor 9134cf5 origin/main` | 历史 70 处（46 赋值式 + 24 手机号），其中 7 处 `1381*****78`；两 commit 均为 `origin/main` 祖先（`is-ancestor=0`）；工作区该号 0 | 部分完成（历史清理待业主批准） |
| A-02 | P1 | 逐条核实工作区 SEC-01 26 处（19 误报 + 7 占位号）；2026-12-14 实测 `project_selfcheck --exclude` 不存在（exit 2），`check_secrets --exclude` 仅排历史文档后仍 15 处；不整文件排除代码/测试以免掩盖真实 key | `CHANGELOG.md`、`HANDOVER.md`、`audit/review-1213/AUDIT-RECEIPT.md` | `5c7aaf0`（首轮 `c523607`） | `python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high`；`python3 scripts/project_selfcheck.py --project SL651 --exclude "sl651-toolkit/audit/*" --json` | 26 处 high（19 赋值式 + 7 手机号），无真实凭据/隐私新增；排除参数实测 exit 2，文档级排除后仍 15 处 | 部分完成（待治理侧修规则/工具） |
| A-03 | P2 | HANDOVER 刷新五段与轮次/基线：`audit-round=review-1213`、`audit-baseline=65d6575`；状态快照/待办/坑/验证命令同步 | `HANDOVER.md` | `c523607` | `python3 scripts/check_handover.py --projects SL651` | `不合格 0`（`✅ SL651`） | 已闭环 |
| A-04 | P2 | `docs/README.md` 文档地图登记 `audit/review-1213/AUDIT-RECEIPT.md`，回执路径约定改为 `audit/轮次/`（历史 r01 保留） | `docs/README.md` | `c523607` | `python3 scripts/check_links.py --root /Users/wainshine/Workman/SL651` | 60 个 Markdown/55 条链接，无断链 | 已闭环 |
| A-05 | P2 | CHANGELOG `[未发布]` 建立本轮变更/安全条目；`[1.6.0]` 占位号字面量改打码并加修正说明（该版本未打 tag） | `CHANGELOG.md` | `c523607` | `grep -n "review-1213" CHANGELOG.md` | 命中本轮条目 | 已闭环 |
| A-06 | P3 | `.gitignore` 按治理模板分节补齐系统/编辑器、Python 缓存、凭据常用项（原有数据/凭据规则保留） | `.gitignore` | `c523607` | `git check-ignore -v .DS_Store .pytest_cache/x .env` | 三条均命中对应规则 | 已闭环 |
| A-07 | P3 | AGENTS 文档头补版本、自检项规则号从已并入的 SEC-07/SEC-09 更正为 SEC-01、常用命令补 `project_selfcheck.py` | `AGENTS.md` | `c523607` | `grep -n "SEC-01" AGENTS.md` | 命中 SEC-01 条目 | 已闭环 |
| A-08 | P2 | 复核历史 tag 类型：13 个均为 lightweight（0 annotated），与 VER-12「tag 一律 annotated」不符；按 VER-14 不移动、不删除，只列决策请求（保留+后续 annotated／授权重建／登记豁免） | `HANDOVER.md`、`CHANGELOG.md`、`audit/review-1213/AUDIT-RECEIPT.md` | `5c7aaf0` | `git for-each-ref refs/tags --format='%(refname:short) %(objecttype)'` | 13 个 `objecttype=commit`；`annotated_total=0`；`v1.6*/v1.7*` tag 数 0（1.7.0 未发版） | 未整改（待业主决策，未动 tag） |
| A-09 | P2 | AGENTS v1.2 改写 Git 边界：只禁 `pull`/`push`/`reset`/`checkout`/改历史；本地 `add`/`commit` 允许（作者 `yiAgent` + `AI-Harness`/`AI-Model` trailer）；不要求 GitHub CLI，GitHub Desktop 可用；`pull` 不是 commit 前置。同步 HANDOVER 决策/坑与 CHANGELOG | `AGENTS.md`、`HANDOVER.md`、`CHANGELOG.md` | `5c7aaf0` | `grep -n "Git 边界" AGENTS.md` | 命中新口径；原「不 git commit / git push」表述已删除 | 已闭环 |

**附注（报告之外、只读核实，不占问题编号）**：registry 中 SL651 为 `T2/workman/health=fail`，由治理侧维护，本轮未改 registry；治理仓 `reports/dispatch/review-1213-workman/RESULT-workman.md` 的回读结论（P0=1/P1=1/P2=0、secrets 26、工具缺 `--exclude`）与本回执一致。

## 3. 逐条证据

> 环境：本机 Python 3.14.2（pytest 9.1.0）；治理仓按 `machine_profile.py` 本机实际路径 `/Users/wainshine/Workman/yiAgent`（提示词中的 `/Users/wainshine/newAI/yiAgent` 在本机不存在）。时间：2026-12-13 21:54~21:56、2026-12-14 03:29~03:30（Asia/Shanghai）。

### A-01（历史疑似真实手机号）

- **原问题与证据**（引 r01 回执 + HANDOVER known_gaps）：r01 已将 5 个跟踪文件 7 处 11 位手机号替换为占位示例号（commit `1d6ff8c`），但历史提交仍含原号码，清理属破坏性操作，待业主批准。
- **影响面（2026-12-14 复核，未做任何清理）**：

```text
入库：是。7 处 1381*****78 位于 5 个跟踪文件的历史版本：
  sl651-toolkit/audit/acceptance_v1.4.0.md、sl651-toolkit/audit/audit_report_v2.6.md、
  sl651-toolkit/docs/fix_plan_v1.4.0.md、sl651-toolkit/sl651/encoder.py、
  sl651-toolkit/tests/test_protocol_contracts.py
可达：是。commit cf0c2d1（1 处）、9134cf5（6 处）均为 origin/main 祖先
  （命令：git merge-base --is-ancestor cf0c2d1 origin/main 与
  git merge-base --is-ancestor 9134cf5 origin/main，输出均为 exit 0）；
  origin/main 当前 7689f46（reflog 显示由业主侧 push 更新）。
权限/可见性：远端 https://github.com/wainshine/SL651.git；仓库可见性与协作者权限
  本机无法离线判定（未使用 GitHub CLI/网络查询），需业主确认。
工作区：r01 后该号在工作区为 0（check_secrets 工作区扫描无 1381*****78 命中）。
其他载体：git ls-files 未发现 .env/*.pem/*.key/token/credential/secret/id_rsa 等跟踪文件；
  无 evidence/ 目录、无对象库残留（对象库问题仅 CDACO 等仓，本仓不适用）。
处置：不自行删除、不轮换、不 rewrite；待业主书面批准后另开会话。
时间：2026-12-14 03:29
```

- **历史扫描证据**：

```text
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --history --json
输出：total=70；by_severity high=70；手机号 24（其中 7 处 masked=1381*****78）、赋值式凭据 46
      1381*****78 分布：commit 9134cf5×6、commit cf0c2d1×1；路径 5 个
时间：2026-12-13 21:55 / 2026-12-14 复核
```

- **回归测试**：本轮未改业务代码/历史，`bash scripts/check.sh` → `12/12 个套件全部通过`；工作区扫描无 `1381*****78` 命中。
- **关联变更**：HANDOVER 第 2 节 P0 与 `known_gaps` 保留并写明责任人/阻塞；CHANGELOG `[未发布]` 安全条目登记影响面（无代码变更）。
- **说明**：治理仓 `registry/secrets-history-allowlist.yaml` 的 D-030 例外只覆盖治理仓审计快照中的 `1380*****00` 测试假号，不覆盖本仓历史中的 `1381*****78`；`reports/dispatch/review-1213-workman/RESULT-workman.md` 也判定“业务仓历史 P0 仍开”；不得据此宣称已闭环。

### A-02（SEC-01 工作区扫描误报与排除工具缺口）

- **原问题与证据**：`project_selfcheck.py --project SL651 --json` 基线 FAIL（`check_secrets` exit 1，27 high）；首轮打码后为 26 high。
- **逐条分类**（26 处，均无真实凭据）：

```text
19 处「赋值式凭据」误报：
  sl651-toolkit/sl651/decoder.py:78,489,511,709,820,883,987（协议密码字段/局部变量/结果字段）
  sl651-toolkit/tools/simulate_cli.py:199,213,262,298（mqttx/引擎关键字参数与校验表达式）
  sl651-toolkit/tests/test_sl651.py:332（编码器 password 关键字参数）
  sl651-toolkit/audit/audit_report_v2.5.md:183,365、v2.9.md:143、v3.0.md:197,426、v3.1.md:162（历史报告代码示例）
  sl651-toolkit/docs/fix_plan_v1.4.0.md:502（历史修复计划代码示例）
7 处「手机号」= r01 占位测试假号 1380*****00（业主 D-030 已确认同类测试假号非真实隐私）：
  acceptance_v1.4.0.md:28、audit_report_v2.6.md:157,235、fix_plan_v1.4.0.md:447、encoder.py:77、test_protocol_contracts.py:117,120
```

- **排除口径实测（2026-12-14，按本轮指令尝试）**：

```text
命令：python3 scripts/project_selfcheck.py --project SL651 --exclude "sl651-toolkit/audit/*" --json
输出：project_selfcheck.py: error: unrecognized arguments: --exclude ...；exit 2
      （help 实测参数仅 --project/--repo/--run-tests/--history/--json/--out）
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high \
      --exclude "sl651-toolkit/audit/*,sl651-toolkit/docs/fix_plan_v1.4.0.md" --quiet
输出：check_secrets: 15 项风险（high=15）；剩余命中在 decoder.py/encoder.py/
      tests/test_protocol_contracts.py/tests/test_sl651.py/tools/simulate_cli.py
```

- **结论与理由**：`project_selfcheck` 无 `--exclude`（治理工具缺口，已在 HANDOVER 记录并建议治理侧补）；`check_secrets` 的排除是**路径级**，排除历史文档后仍有 15 处落在核心代码/测试，若整文件排除将掩盖未来真实 key，违背“不得掩盖真实 key”。故**不采用排除换取 PASS**，A-02 维持未闭环，真实凭据判断仍以逐条核实为准（26 处均非凭据）。
- **整改后证据**：

```text
命令：python3 scripts/check_secrets.py --path /Users/wainshine/Workman/SL651 --fail-on high --json
输出：total=26；by_severity high=26；手机号 7 + 赋值式凭据 19
命令：python3 scripts/project_selfcheck.py --project SL651 --json（HEAD 5c7aaf0）
输出：result=FAIL；仅 check_secrets exit 1（26 项风险，high=26）；其余 4 门禁 exit 0
时间：2026-12-14 03:30
```

- **回归测试**：`bash scripts/check.sh` → 12/12；`python3 -m pytest -q tests` → 206 passed（本轮未改业务代码，测试不受影响）。
- **关联变更**：CHANGELOG `[未发布]` 安全条目；HANDOVER 第 2 节 P1 治理侧修规则待办、第 3.2 节坑。
- **治理侧修法建议（只读，改由治理仓执行）**：① 工作区扫描对“同行标注占位示例号/业主裁定号（如 D-030）”增加例外，或提供项目级登记；② 赋值式凭据校验排除 `0x` 十六进制协议字段、`args.*`/`int(...)` 等代码表达式；③ `project_selfcheck.py` 增加 `--exclude` 并透传 `check_secrets`，排除理由须进回执。

### A-03（HANDOVER 轮次/状态未刷新）

```text
命令：python3 scripts/check_handover.py --projects SL651
输出：check_handover 1.0.0｜项目 1｜外围豁免 0｜不合格 0；✅ SL651
命令：grep -nE "audit[_-](round|baseline)" HANDOVER.md
输出：audit-round：review-1213；audit-baseline：65d6575
时间：2026-12-13 21:54；2026-12-14 03:30 复跑仍为不合格 0
```

### A-04（文档地图未登记回执）

```text
命令：python3 scripts/check_links.py --root /Users/wainshine/Workman/SL651
输出：扫描 60 个 Markdown 文件，检查 55 条相对链接/锚点；✅ 未发现断链
命令：grep -n "review-1213" docs/README.md
输出：第 22/45/55/56/80 行含本轮回执路径与登记（第 80 行为索引第 25 项）
时间：2026-12-13 21:56；2026-12-14 复跑无断链
```

### A-05（CHANGELOG 未留痕）

```text
命令：grep -n "review-1213" CHANGELOG.md
输出：第 16/20/21/22/23/24/28/29 行（首轮）；2026-12-14 追加 A-01/A-02/A-08/A-09 条目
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
输出：第 88 行含 SEC-01 自检项；第 3 行状态为“生效 v1.2｜...（v1.2：2026-12-14 按本轮授权改写 Git 边界）”
时间：2026-12-13 21:55；2026-12-14 更新到 v1.2
```

### A-08（历史 lightweight tag，待业主决策）

```text
命令：git for-each-ref refs/tags --format='%(refname:short) %(objecttype)'
输出：13 行，全部为 commit（lightweight）：v1.2.1 v1.2.2 v1.2.3 v1.2.4 v1.2.5 v1.2.6
      v1.2.7 v1.2.8 v1.3.0 v1.3.1 v1.4.1 v1.5.0 v1.5.1
命令：git for-each-ref refs/tags --format='%(objecttype)' | grep -c '^tag$'
输出：0（annotated=0）
命令：git tag -l 'v1.6*' 'v1.7*' | wc -l
输出：0（VERSION=1.7.0，v1.6.0/v1.7.0 未打 tag）
规范依据：docs/03 VER-12「tag 一律 annotated」；VER-14「已发布 tag 不可移动/删除/覆盖」
时间：2026-12-14 03:29
```

**决策请求（不动 tag，待业主选择）**：

| 选项 | 做法 | 影响 | 建议 |
|---|---|---|---|
| A | 保留 13 个历史 lightweight tag 不动，登记为历史例外；从下一次正式发版起只用 annotated tag | 零破坏；历史 tag 仍可被移动（但无人计划动它）；需在治理仓/本仓留痕 | ✅ 推荐 |
| B | 业主授权后在原 commit 上补建同名 annotated tag（替换 lightweight） | 需删旧 tag + 新建 + force push tag，属 VER-14/GIT-06 破坏性操作，且会改变 tag 对象 | ❌ 不推荐 |
| C | 保留并在治理仓 `DECISIONS`/例外台账登记豁免（与 A 组合） | 审计可追溯；需治理侧台账 | ✅ 与 A 组合 |

### A-09（本仓 Git 边界改写）

```text
命令：grep -n "Git 边界" AGENTS.md
输出：第 39 行“Git 边界：只禁 pull/push/reset/checkout/改历史；本地 add/commit 允许（作者 yiAgent <yiAgent@local>，正文末两行 AI-Harness/AI-Model）；不要求 GitHub CLI，GitHub Desktop 可用；pull 不是 commit 前置”
命令：sed -n '3p' AGENTS.md
输出：状态：生效 v1.2｜...（v1.2：2026-12-14 按本轮授权改写 Git 边界）
命令：grep -n "不 git commit" AGENTS.md
输出：无命中（旧表述已删除）
时间：2026-12-14 03:30
```

## 4. 未闭环与豁免

| 问题ID | 状态 | 卡点 | 计划完成 | 申请豁免？ |
|---|---|---|---|---|
| A-01 | 部分完成 | 历史 7 处 `1381*****78` 已推送（`origin/main` 祖先可达），清理需 `git filter-repo` + 强制推送 + 协作者通知，属 GIT-06 破坏性操作，须业主书面批准；本会话未做任何 rewrite | 业主批准后另开会话；无批准则保持现状并继续阻断发版 | 否（P0 为 L0 不可豁免） |
| A-02 | 部分完成 | `check_secrets.py` 工作区扫描不认占位标注/业主裁定，且赋值式凭据校验把协议密码字段与代码表达式计为 high；`project_selfcheck.py` 无 `--exclude`（exit 2），路径级排除会掩盖真实 key 风险 | 治理侧修规则/工具后复跑 `project_selfcheck.py --project SL651` | 否（按误报上报，不申请豁免） |
| A-08 | 未整改 | 13 个历史 lightweight tag 与 VER-12 不符；移动/删除/替换属破坏性操作，须业主选择选项 A/B/C | 业主书面口径后登记；不阻断当前 1.7.0（未发版） | 否（等待决策，不申请豁免） |

## 5. 残留风险与说明

- **提交状态**：`origin/main` 已被业主侧推到 `7689f46`（reflog“update by push”，非本会话操作）；本会话新增 `5c7aaf0`（收口文档）与本回执更新提交未 push。`git rev-list --count origin/main..HEAD` 以实际输出为准（收口后为 2）。
- **未提交改动**：收口编辑完成后按本地 `add`/`commit` 提交，`git status --porcelain` 为空；不 push、不 tag、不合 main、不改历史。
- **指令依赖缺口**：指令引用的治理决策 D-031/D-032/D-033 在治理仓（HEAD `2f29209`）全仓 grep **0 命中**，`DECISIONS.md` 最新为 D-030；本轮按现行 `docs/04 GIT-08/GIT-14`、`docs/03 VER-12/VER-14`、`docs/05 A4.3` 与回执口径执行，未臆造决策。
- **工具缺口**：`project_selfcheck.py` 无 `--exclude`（`--help` 实测）；治理仓 `RESULT-workman.md` 也把该缺口列为多仓同点，建议按 docs/14 §14.3.1 走标准/工具 REQ，不逐仓打补丁。
- **A-01 权限面**：远端为 `github.com/wainshine/SL651`；仓库可见性/协作者权限本机无法离线判定（未使用 GitHub CLI/网络查询），历史泄露面评估需业主确认。
- **环境差异**：本机 Python 3.14.2 验证；CI 矩阵 3.10~3.12 本轮未实跑（无 push/CI 触发），以既有 CI 配置与 `scripts/check.sh` 为准。
- **范围外发现（不在本仓修）**：`registry/projects.yaml` 中 SL651 `health: fail`、`docs_grade: B` 为治理侧台账；结构/tier/监控变更须先问业主。
- **证据目录**：本仓无 `evidence/` 历史目录（`find` 0 命中），A4.3 的“>5 文件合并”不适用；证据以回执内命令+输出快照承载。
- **历史审计报告**：未改 `sl651-toolkit/audit/` 历史报告结论/编号/日期；仅首轮对 CHANGELOG 占位号字面量打码（该版本未打 tag）。
- **L2 边界**：本回执为项目自审/自服务回执，不是独立审计结论，不替代 L2；治理侧可只读抽检并在 `reports/CURRENT.md`/`reports/audits/INDEX.md` 汇总，不代签。

## 6. 验收记录（以治理侧只读复跑为准）

| 复验项 | 做法 | 结果 |
|---|---|---|
| 抽查 A-01 | 重新执行 `check_secrets.py --history --json`，核对 `1381*****78` 7 处与 `is-ancestor` | 自审已复核（2026-12-14）；待 L2/治理侧复验 |
| 抽查 A-02 | 重新执行 `check_secrets.py --fail-on high` 与 `project_selfcheck --exclude` | 自审已复核：26 处分类成立；`--exclude` exit 2；待治理侧修规则/工具 |
| 抽查 A-03/A-04/A-09 | `check_handover.py`、`check_links.py`、`grep "Git 边界"` | 自审通过（不合格 0 / 无断链 / 新口径命中）；待复验 |
| 抽查 A-08 | `git for-each-ref refs/tags` 核对 13 lightweight / 0 annotated | 自审已复核；待业主决策后复验 |
| 复现证据有效性 | 上述命令可独立运行，输出与回执一致（2026-12-14 03:29~03:30 实测） | 待复验 |
| 是否引入新问题 | `project_selfcheck.py --project SL651 --json`（HEAD `5c7aaf0`）→ audit_projects 0 问题、handover/drift/test_gate exit 0 | 自审无新增；待复验 |

- 复验人：治理侧只读抽检 / 后续 L2 审计会话（待开）｜复验日期：待定｜结论：待复验（自审不替代 L2）
- 签字：不需要人工 md 签字；验收结论以治理仓 `reports/CURRENT.md` 与 `reports/audits/INDEX.md` 为准（AUD-27）。

## 7. 2026-12-14 收口补充记录

本轮收口提交：`5c7aaf0`（AGENTS v1.2 Git 边界、HANDOVER 状态/决策/坑、CHANGELOG 未闭环条目）；本回执更新随收口回执提交，HEAD 以 `git log --oneline -1` 为准。

```text
=== 2026-12-14 03:30 HEAD=5c7aaf0 selfcheck ===
head 5c7aaf0 dirty False result FAIL generated 2026-12-14 03:30
  audit_projects 0 issues=0 P0=0 P1=0 P2=0
  check_handover 0   ✅ SL651
  check_drift 0 ✅ 未发现文档漂移
  check_secrets 1 check_secrets: 26 项风险（high=26）
  check_test_gate 0   ✅ SL651: bash scripts/check.sh（未执行，--run 可验证）

=== 2026-12-14 03:30 check.sh ===
结果: 12/12 个套件全部通过
check_exit=0

=== 2026-12-14 03:30 pytest ===
206 passed in 5.48s

=== git status --porcelain ===
（空；dirty_lines=0）
```

- 未闭环/待业主：A-01 历史 PII 清理（P0，需书面批准）；A-08 历史 lightweight tag 处置（需业主选项 A/B/C）。
- 待治理侧：A-02 规则误报 + `project_selfcheck --exclude` 缺参；D-031/D-032/D-033 在治理仓未落地。
