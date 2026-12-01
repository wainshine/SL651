# SL651 水文规约工具包 交接文档（HANDOVER）

> 文档ID：`SL651-HO-001`｜状态：生效｜归属：主会话｜生效：`2026-12-01`
> 更新：`2026-12-01 23:45`｜更新者：W1 规范化整改会话（DSH）｜会话类型：规范化整改（W1）
> session-id：`w1-sl651-2026-12-01`｜goal：完成 W1 规范化整改（B 档文档包 + 版本唯一源 + 本地门禁 + 隐私占位 + Gen3 自审计报告入库承接）
> audit-round：`1`｜audit-baseline：`/Users/wainshine/Workman/yiAgent/reports/audits/SL651-2026-12-01.md`
> 关联：[README](./README.md)、[AGENTS](./AGENTS.md)、[CHANGELOG](./CHANGELOG.md)、[CONTRACTS](./CONTRACTS.md)、[文档地图](./docs/README.md)

## 1. 状态快照

| 项 | 值 |
|---|---|
| 当前版本 | `1.5.1`（唯一源：仓根 `VERSION`；包内 `sl651/__init__.py` 的 `__version__` 与之同步，本次整改未改代码，见 CONTRACTS 已知限制） |
| Git 分支 / HEAD | `main` / 整改基线 `ef6ec39`（tag `v1.5.1`）；本批整改提交后的 HEAD 见 `audit/r01/AUDIT-RECEIPT.md` 与 `git log --oneline -6` |
| 未提交改动 | 无（收工时 `git status --porcelain` 为空；无残留过程文件） |
| 版本域 | 产品版本 |
| 最近一次验证 | `bash scripts/check.sh` → exit 0，末行 `12/12 个套件全部通过`（2026-12-01 23:41，本机 Python 3.14.2） |
| 已知失败/报错 | 无（治理侧 `check_secrets --fail-on high` 因 SEC-09 已知误报 exit 1，见第 2 节 P2 与回执 §4） |
| 后台任务 | 无 |
| 环境状态 | 本机 Python 3.14.2；PyYAML、flask 已安装；MQTT 模拟需系统 `mqttx` CLI（非必需） |

**未提交改动明细**：

```text
（无；收工时 git status --porcelain 为空）
```

**最近完成的事**（最多 5 条，按时间倒序）：

1. Gen3 自审计报告 v3.2 原样入库并逐条承接进本文件 `known_gaps`（P1-D10-01；验证：`git ls-files sl651-toolkit/audit/audit_report_v3.2.md` 非空）。
2. 隐私整改：5 个跟踪文件 7 处 11 位手机号替换为 `13800138000`（占位示例号），工作区 `check_secrets` SEC-07=0（P0-D7-01；验证命令见第 4 节）。
3. 仓库根 B 档文档包落地：`VERSION`/`AGENTS.md`/`HANDOVER.md`/`CHANGELOG.md`/`CONTRACTS.md`/`docs/README.md`（P2-D1-01~04、P2-D1-06、P2-D8-01）。
4. 本地门禁 `scripts/check.sh` 上线并实跑 exit 0（P2-D5-01；复用 CI 同一条 `tests/run_all.py`）。
5. 根 `README.md` 九段式重写、3 处文档版本指针化、`.gitignore` 补凭据规则、历史 handoff 文档加收编指针（P2-D1-05、P2-D8-01、P2-D1-02）。

## 2. 待办

| 优先级 | 事项 | 下一步动作（可直接执行） | 验收标准 | 阻塞/依赖 |
|---|---|---|---|---|
| P0 | **Gen3 代码审计 P0×8 修复**（阻断发版；本次只承接不修） | 新建代码修复会话：读 `sl651-toolkit/audit/audit_report_v3.2.md` §八，先按 T-01 把 5 个假绿测试改成数值级断言并跑红，再修 F-25（mqttx 成功语义）/F-27/F-28（引擎生命周期）/F-01/F-10/F-11/F-12（数据正确性）/S-1（密码脱敏） | `bash scripts/check.sh` 全绿且新增断言可防复发；v3.2 §八 P0 逐项复验通过 | 需独立修复会话（不在 W1 范围） |
| P0 | **历史提交手机号清理**（已入 git 历史并已推送，破坏性操作） | 业主批准后另开会话用 `git filter-repo` 清理并协调强制推送与仓库方通知；本会话未做任何 rewrite | 业主书面批准 + 历史扫描 SEC-07=0 | 待业主批准（治理红线：破坏性操作先问人） |
| P1 | **Gen3 代码审计 P1×8 修复**（代表：F-23/F-26/F-28/F-31/T-01 等） | 按 v3.2 §八 P1 排期；先修测试再改实现 | 复验通过、能力矩阵与实现一致 | 排在 P0 之后 |
| P2 | SEC-09 误报（18 处）与治理脚本口径 | 不动业务代码；向治理侧反馈 `check_secrets` 对 `password=`/变量名/函数调用的误报模式 | 治理侧规则调优后该仓 exit 0 | 治理仓负责 |
| P2 | SL427 下行帧解码 0 覆盖（v3.2 F-23/D-2） | 实现下行 D 域解析，或把能力矩阵改为“—”；两者择一并在 CONTRACTS 同步 | 复验通过且文档一致 | 修复会话 |
| P3 | 工程化与测试架构（v3.2 A-7/T-02~T-06：pyproject、pytest、coverage、CI 门禁、性能回归） | 按 v3.2 §八 P1-9/P2-12 排期 | 新一轮审计通过 | 长期 |

## 3. 决策与坑

以下记录本批整改（W1）的关键取舍与已踩的坑；新坑按行追加，修好的标“已解决/规避中/未修”。

### 3.1 最近决策

| ID | 决策 | 原因 | 记录位置 |
|---|---|---|---|
| D-2026-12-01-1 | 版本唯一源设为仓根 `VERSION`（`1.5.1`），其余文档只写指针 | tag `v1.5.1`=HEAD；消除 5 处副本漂移源 | 本文件、[CHANGELOG](./CHANGELOG.md)、[CONTRACTS](./CONTRACTS.md) |
| D-2026-12-01-2 | 隐私占位统一用 `13800138000`，且在同行标注“占位示例号” | 满足治理 `check_secrets` 的行级占位放行；测试保持 11 位 BCD 与断言口径不变 | `audit/r01/AUDIT-RECEIPT.md`、[CHANGELOG](./CHANGELOG.md) |
| D-2026-12-01-3 | 历史审计留痕只做“号码→占位”最小替换，不改结论/编号/日期 | 保持审计可追溯，符合 `audit/` 只追加原则（META-07） | 回执 §2/§3 |
| D-2026-12-01-4 | 历史交接文档 `handoff_*.md` 原地加“已收编”指针，不搬移、不改正文 | 满足 DOC-19 收编要求，同时保留历史快照 | [docs/README.md](./docs/README.md) |
| D-2026-12-01-5 | W1 不改业务代码（唯一例外是隐私占位与测试夹具数值） | 治理红线：接入批次只做文档/配置/门禁；代码问题（Gen3 P0/P1）承接而非冒充闭环 | 本文件第 2 节 |

### 3.2 坑（隐性知识，最重要）

| 症状 | 触发条件 | 原因 | 规避/解决 | 状态 |
|---|---|---|---|---|
| `python tests/run_all.py` 报模块导入失败/路径错误 | 在仓库根 `SL651/` 执行 | 测试与 CLI 按 `sl651-toolkit/` 为 cwd 设计（`sys.path` 相对路径） | 先 `cd sl651-toolkit`；`scripts/check.sh` 已自动处理 | 规避中 |
| `bash scripts/check.sh` 提示找不到脚本 | 用 `sh scripts/check.sh` 或非 bash 执行 | 脚本使用 bash `set -euo pipefail` 与 `CDPATH=` | 一律用 `bash scripts/check.sh` | 已解决 |
| 模拟器“已发送”但 broker 收不到 | MQTT broker 不可达/端口错 | `mqttx` CLI 连接失败仍返回 rc=0（Gen3 v3.2 F-25，未修） | 修复前勿把模拟器当日志可信源；联调先用 TCP 模式或抓包确认 | 未修 |
| 本机测试全绿但 CI 失败 | CI 矩阵 Python 3.10~3.12，本机 3.14.2 | CI 未覆盖 3.14、无 lint/type 门禁（v3.2 T-03） | 以 CI 矩阵为准；升级属 v3.2 P1-9 | 未修 |
| `check_drift` 在 fresh clone 报根目录项缺失 | README 提到 `行业规范/` | 该目录被 `.gitignore` 排除（PDF 不入库），只在本机存在 | 根 README 已移除该根级树项，仅在“已知限制”说明；`行业规范/` 仅本地可选 | 已解决 |
| `check_secrets` 报 SEC-09 但内容是代码 | 扫描 `decoder.py`/`simulate_cli.py` 等 | 规则把 `password`/`key` 一类赋值或函数调用误报为凭据 | 不改业务代码；回执 §4 单列“误报”，不得用 `--fail-on none` 掩盖 | 待治理侧调优 |

## 4. 验证命令

```bash
# 本地门禁（= CI 命令；改完必跑，预计 1~2 分钟）
bash scripts/check.sh; echo "check_exit=$?"
# 期望：exit 0，末行“12/12 个套件全部通过”

# 解码冒烟（在工具包目录）
cd sl651-toolkit && python3 tools/decode_cli.py sl651 --file examples/fujian_messages.txt
# 期望：23 条福建报文全部解码、CRC 通过、退出码 0

# 治理自检（只读；在治理仓执行，GOV_ROOT 指向 Workman 根）
cd /Users/wainshine/Workman/yiAgent && export GOV_ROOT=/Users/wainshine/Workman
python3 scripts/check_handover.py --projects SL651    # 期望：不合格 0
python3 scripts/check_drift.py --projects SL651       # 期望：0 漂移
python3 scripts/check_test_gate.py --projects SL651 --run   # 期望：pass, exit 0
python3 scripts/check_secrets.py --path ../SL651 --fail-on high   # 期望：SEC-07=0（SEC-09 误报仍 exit 1）
python3 scripts/check_links.py --root ../SL651        # 期望：无断链
```

| 验证项 | 命令 | 期望结果 | 上次结果 |
|---|---|---|---|
| 本地门禁 | `bash scripts/check.sh` | exit 0，末行 `12/12 个套件全部通过` | 2026-12-01 通过 |
| 福建真实语料 | `python3 tools/decode_cli.py sl651 --file examples/fujian_messages.txt` | 23 条 CRC 通过 | 2026-12-01 通过（含在门禁内） |
| 交接检查 | `python3 ../yiAgent/scripts/check_handover.py --projects SL651` | 不合格 0 | 2026-12-01 通过 |
| 文档漂移 | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 0 漂移 | 2026-12-01 通过 |
| 测试门禁 | `python3 ../yiAgent/scripts/check_test_gate.py --projects SL651 --run` | pass | 2026-12-01 通过 |
| 隐私扫描 | `python3 ../yiAgent/scripts/check_secrets.py --path ../SL651 --fail-on high` | SEC-07=0（exit 1 因 SEC-09 误报） | 2026-12-01 通过（SEC-07=0） |

## 5. 下一步第一个动作

**动作**：新建代码修复会话，读 `sl651-toolkit/audit/audit_report_v3.2.md` §八 P0 清单，先按 T-01 把“充值量/符号水位/旧方言/54H/下行”5 个假绿测试改为数值级断言并跑红，再修 F-25（`mqttx` 成功语义，`simulator/sender.py`）。

**为什么是它**：Gen3 自审计 P0×8 未闭环，按治理红线 8 不得交付/发版；其中测试假绿（T-01）是历史多轮漏报的根因，必须先红后修。

**做完后的预期状态**：`bash scripts/check.sh` 仍 exit 0 且新增断言在“错误实现”下会失败；本文件第 2 节 P0 条目更新、回执另发。

**如果做不下去**：环境无 `mqttx` 时先用注入 Sender 的单测覆盖 F-25，真实 broker 联调配环境另排；先跑 `python3 -m pytest -q tests` 收集现状（本机实测 185 项可收集），再决定修复批次。

---

## 交接自检（结束会话前逐项确认）

- [x] 第 1 节的时间、版本、分支、验证结果是刚才真实跑出来的，不是记忆。
- [x] 第 2 节 P0 条目已写清阻塞原因与责任人（Gen3 修复会话 / 业主批准）。
- [x] 新踩的坑已写入第 3.2 节，正在处理的坑标注状态。
- [x] 第 4 节命令复制即可运行，不含未定义变量。
- [x] 第 5 节只留一个动作（Gen3 P0 修复，先测试后实现）。
- [x] audit-round / audit-baseline 已更新（指向首轮审计报告路径）。
