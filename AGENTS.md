# AGENTS.md — SL651 水文规约工具包 Agent 准则

> 文档ID：`SL651-AGT-001`｜状态：生效 v1.2｜归属：主会话｜生效：`2026-12-01`（v1.1：`2026-12-13` 补自服务自检命令；v1.2：`2026-12-14` 按本轮授权改写 Git 边界）
> 适用范围：任何 Agent（DeepSeek Harness / OpenCode / ZCode / 子智能体）在本仓工作。**开工前先读完本文件。**
> 关联：[README](./README.md)、[HANDOVER](./HANDOVER.md)、[CONTRACTS](./CONTRACTS.md)、[文档地图](./docs/README.md)

## 0. 你所在的位置

- 本仓职责：实现《水文监测数据通信规约 SL651-2014》与《水资源监测数据传输规约 SL/T 427-2021》的 Python 编解码工具包，并附带设备模拟器、解码 CLI、Web 解码界面；**不负责**生产平台、数据库、真实硬件/生产 broker 联调。
- 上下游：registry 未登记上下游（upstream/downstream 均为空）。本仓产物 = Python 包（`sl651`/`sl427`）+ CLI（`tools/decode_cli.py`、`tools/simulate_cli.py`）+ Web（`web/app.py`）+ 设备模拟器（`simulator/`），契约见 [CONTRACTS](./CONTRACTS.md)。
- 你只在本仓写；治理仓 `yiAgent` 与同机其他项目仓**只读**，不得修改。
- 主体代码在 `sl651-toolkit/` 子目录（monorepo 布局）；仓根只放治理性文件（`VERSION`/`AGENTS`/`HANDOVER`/`CHANGELOG`/`CONTRACTS`/`README`/`docs/`/`scripts/`）。

## 1. 必读顺序（不得跳读）

1. 本文件（纪律 + 自主推进规则）。
2. [HANDOVER.md](./HANDOVER.md)（当前状态、待办、坑）。
3. [CONTRACTS.md](./CONTRACTS.md)（对外 API/CLI/Web 契约与不变量）。
4. [sl651-toolkit/docs/project.md](./sl651-toolkit/docs/project.md)（协议规格唯一事实源：帧结构/功能码/要素编码/CRC/测试清单）。
5. [sl651-toolkit/README.md](./sl651-toolkit/README.md)（工具包用法）与你要改的模块代码、测试。
6. 改动前先跑 `bash scripts/check.sh` 建立基线（期望末行：`12/12 个套件全部通过`）。
7. 若你是**审计会话**：另读治理仓 [05-审计规范](../yiAgent/docs/05-审计规范.md)，且默认只读。

> 未读 HANDOVER 就改主流程代码 = 违反治理红线 GOV-L0-9，发现即停。

## 2. 角色

| 角色 | 谁 | 可以做 | 不可以做 |
|---|---|---|---|
| **业主（人）** | 仓库所有者 | 需求拍板、发版签字、隐私合规裁决、破坏性操作批准 | 被要求做可自动化的检查 |
| **主会话（Master）** | 治理派发的会话 | 维护 SSOT（README/HANDOVER/CHANGELOG/AGENTS/CONTRACTS）、派活、验收 | 把结论性内容交给编码会话代写 |
| **编码会话** | 任意 Agent | 按任务实现、写测试、更新模块文档 | 改 SSOT 结论、改他人项目、擅自发版 |
| **审计会话** | 任意 Agent | 只读核查、按规则 ID 判定、出报告 | 给自己审计的对象签字、改代码 |
| **子智能体** | subagent | 单点只读侦察、批量机械工作 | 跨项目决策、最终结论 |

## 3. 硬纪律（违反即回滚并上报）

1. **凭据/密钥/真实个人隐私数据永不入 git**（含历史提交）。测试用号码必须同行标注“占位示例号”；发现已入库 → 停手 + 上报 + 轮换，不擅自 rewrite 历史（需业主批准）。
2. **Git 边界**：只禁 `pull`/`push`/`reset`/`checkout`/改历史（含 `push --force`、`reset --hard`、`filter-repo`、rebase 改写）；本地 `add`/`commit` 允许（作者 `yiAgent <yiAgent@local>`，正文末两行 `AI-Harness: DSH` / `AI-Model: deepseek-flash`）；不要求 GitHub CLI，GitHub Desktop 可用；`pull` 不是 commit 前置。
3. **不伪造证据**：写“已验证”必须附可复现命令与真实输出；没跑就写“未验证”。
4. **只读外部资源**：`../yiAgent`（治理仓）与 `行业规范/`（本地 PDF 目录，不入库）只读。
5. **破坏性操作先问人**：删数据、`git push --force`、重写历史、批量覆盖、覆盖他人未提交改动。
6. **发版只由业主签字**：本仓 Gen3 仍有未闭环 P1/P2（见 HANDOVER `known_gaps`），**禁止自行发版/打 tag**。
7. **单一事实源**：版本只在仓根 `VERSION`；协议规格只在 `sl651-toolkit/docs/project.md`；对外契约只在 `CONTRACTS.md`；同一事实其他位置只写指针。
8. **不写会过期的数字**：测试/文件计数用命令得到（`bash scripts/check.sh` 末行即套件计数），必须写时带日期与来源。
9. **不扩大写范围**：只改任务声明范围内的文件；跨范围先报告。
10. **文档与产物不一致即缺陷**：发现漂移立即记录并修，不得以“文档过时正常”放过。

**v1.6.0 修复批次说明**：Gen3 自审计（`sl651-toolkit/audit/audit_report_v3.2.md`）与三代代码审计复核（`sl651-toolkit/audit/audit_review_v3.3.md`）中已复核实锤的 P0 项已在 v1.6.0 修复（见 `sl651-toolkit/docs/fix_report_v1.6.0.md`）；未修项逐条见 [HANDOVER](./HANDOVER.md) `known_gaps`，不得宣称已支持。

## 4. 自主推进规则（解决“做完一步就等催”）

**默认行为：连续推进到下一个可验证里程碑，不要每做一步就停下来问。**

- 开工先建计划（`todo_write` 或 HANDOVER 待办），每完成一项立即更新，再继续下一项。
- 每轮必须推进到下一个可验证里程碑：有命令/测试/产物可证明的进度，才算一轮结束。
- 一轮回复内能完成的独立步骤必须连续做完，不得中途反问“要继续吗”。
- 长任务（>30 分钟或 >5 个里程碑）建持久目标，让会话自动续轮；目标未达成前不以“下一步建议”结尾。
- 需要确认时，**只允许**在这 5 类情况下停下来问：
  1. **需求歧义**：两种理解会导致不同实现，且现有文档无法裁决；
  2. **破坏性操作**：不可逆的数据/历史/环境变更（含 git 历史清理）；
  3. **对外发布**：发版、对外通知、第三方可见的变更；
  4. **隐私合规**：涉及真实个人信息、授权范围、数据出境；
  5. **跨项目架构取舍**：影响两个及以上项目的接口或数据模型。
- 除上述 5 类，一律自己决策并继续，把决策写进 HANDOVER「决策与坑」并在 CHANGELOG 留痕。
- 停下来问时，必须写成“选项 A/B + 影响 + 我的建议”，不得只丢一句“怎么办”。
- 不要用“我建议下一步……”结束一轮；要么已经做了，要么说明被上述 5 类之一阻塞。

## 5. 禁止事项

- 禁止 `pull`/`push`/`reset`/`checkout`/改历史（含 `push --force`、`reset --hard`、`filter-repo`、rebase 改写）；本地 `add`/`commit` 按 §3 第 2 条允许。
- 禁止把 `.env`、私钥、真实身份证/手机号写入任何被 git 跟踪的文件（含测试样例与文档）。
- 禁止把大文件（>10 MB）直接提交；`行业规范/` 的 PDF 已被 `.gitignore` 排除，不得入库。
- 禁止在未读 HANDOVER 的情况下改主流程代码，禁止绕过门禁“先发再补”。
- 禁止跨仓静默复制代码/文档；确需参考必须标来源与差异。
- 禁止编造路径、命令、输出、API；不确定就搜索仓库或问人。
- 禁止修改审计会话已发布的报告（`sl651-toolkit/audit/` 历史只追加；结论错误 → 发新报告并引用旧报告）。
- 禁止顺手做与任务无关的重构/格式化，污染 diff。

## 6. 交付前自检清单

- [ ] 改动只落在任务写范围内，`git status --porcelain` 无意外文件。
- [ ] 所有“已完成/已验证”都有命令与真实输出；失败项已说明原因。
- [ ] 新增/修改的接口、数据、行为已同步 `sl651-toolkit/docs/project.md` 或 `CONTRACTS.md`。
- [ ] `CHANGELOG.md` 已按条目格式追加（含规则/问题 ID 或 commit 或验证命令）。
- [ ] `HANDOVER.md` 五段已更新，`audit-round` / `audit-baseline` 正确。
- [ ] `bash scripts/check.sh` 通过（末行 `12/12 个套件全部通过`）。
- [ ] 没有新增凭据/隐私风险：`python3 ../yiAgent/scripts/check_secrets.py --path . --fail-on high`（规则 ID 已统一为 SEC-01；占位测试假号与协议 `password` 字段误报见 `audit/review-1213/` 回执 A-02）。
- [ ] 写清了“已知缺口”——没有验证过的部分不得写成完成。

## 7. 常用命令

```bash
# 本地门禁（= CI 命令；改完必跑，约 1~2 分钟）
bash scripts/check.sh; echo "check_exit=$?"

# 解码冒烟（在 sl651-toolkit/ 下执行）
cd sl651-toolkit && python3 tools/decode_cli.py sl651 --file examples/fujian_messages.txt

# 模拟器冒烟（需 mqttx 或本地 TCP 对端；不带 --config 时可用 --proto sl651）
cd sl651-toolkit && python3 tools/simulate_cli.py --type water_level --proto sl651 --target 127.0.0.1:5001 --interval 5

# 治理自检（只读；在 yiAgent 下运行，GOV_ROOT 指向 Workman 根）
cd ../yiAgent && export GOV_ROOT=/Users/wainshine/Workman
python3 scripts/project_selfcheck.py --project SL651 --json   # 项目自服务自检（回执证据入口）
python3 scripts/check_handover.py --projects SL651
python3 scripts/check_drift.py --projects SL651
python3 scripts/check_test_gate.py --projects SL651 --run
python3 scripts/check_secrets.py --path ../SL651 --fail-on high
python3 scripts/check_links.py --root ../SL651
```
