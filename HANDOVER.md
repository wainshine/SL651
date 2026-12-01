# SL651 水文规约工具包 交接文档（HANDOVER）

> 文档ID：`SL651-HO-001`｜状态：生效｜归属：主会话｜生效：`2026-12-02`
> 更新：`2026-12-02 01:45`｜更新者：代码修复会话（DSH）｜会话类型：编码修复（Batch 1，三代审计复核后）
> session-id：`sl651-fix-v1.6.0-2026-12-02`｜goal：按 `audit_review_v3.3.md` 修复三代审计中已复核实锤的 P0 问题并回归
> audit-round：`1`｜audit-baseline：`/Users/wainshine/Workman/yiAgent/reports/audits/SL651-2026-12-01.md`（代码审计复核另见 `sl651-toolkit/audit/audit_review_v3.3.md`）
> 关联：[README](./README.md)、[AGENTS](./AGENTS.md)、[CHANGELOG](./CHANGELOG.md)、[CONTRACTS](./CONTRACTS.md)、[文档地图](./docs/README.md)
> known_gaps（已知缺口）：Gen3 剩余未修项 F-13/F-23/F-31/F-32/F-34/F-35/F-36/F-40/F-41/F-02/F-03·F-05 家族、架构项 A-1/A-3/T-04；历史提交手机号清理待业主批准；三代报告 4 条待复核。逐条见第 2 节与 `sl651-toolkit/docs/fix_report_v1.6.0.md` §2。

## 1. 状态快照

| 项 | 值 |
|---|---|
| 当前版本 | `1.6.0`（唯一源：仓根 `VERSION`；包内 `sl651/__init__.py.__version__` 已同批同步；**未打 tag、未发版**） |
| Git 分支 / HEAD | `main` / 修复基线 `0e78305`（W1 整改后）；本批提交后的 HEAD 见 `git log --oneline -8` |
| 未提交改动 | 无（收工时 `git status --porcelain` 为空；无残留过程文件） |
| 版本域 | 产品版本 |
| 最近一次验证 | `bash scripts/check.sh` → 12/12 通过；`python3 -m pytest -q tests` → **202 passed**（2026-12-02 01:40，本机 Python 3.14.2） |
| 已知失败/报错 | 无（治理侧 `check_secrets --fail-on high` 仍有 18 处 SEC-09 误报，见第 2 节 P2） |
| 后台任务 | 无 |
| 环境状态 | 本机 Python 3.14.2；PyYAML、flask 已安装；MQTT 模拟需系统 `mqttx` CLI（非必需） |

**未提交改动明细**：

```text
（无；收工时 git status --porcelain 为空）
```

**最近完成的事**（最多 5 条，按时间倒序）：

1. 三代审计复核：逐条复现/去重/抗辩，产出 `sl651-toolkit/audit/audit_review_v3.3.md`（37 条：实锤新增 7 / 重复 21 / 部分成立 5 / 待复核 4）。
2. Batch 1 修复 17 项并新增数值级回归（`sl651-toolkit/docs/fix_report_v1.6.0.md`）：SL427 时钟/有符号 BCD/水质排序/FFxx/54H/BIN 填充；SL651 0x31/45H/站址/BCD 边界；CLI/Web 统一脱敏；mqttx/引擎/RainGenerator/interval/CLI 退出码；6 处假绿测试改数值断言。
3. 版本升至 `1.6.0`（`VERSION` + `sl651/__init__.py` + CHANGELOG + CONTRACTS 同批），未打 tag/未发版。
4. 契约与文档收窄：`CONTRACTS.md` 明示模拟器仅 SL651 帧流、INV-8 覆盖 elements 敏感要素、已知限制按已修/未修重排；根 README/CHANGELOG/HANDOVER 同步。
5. 测试基线：`pytest -q tests` 185 → **202 passed**；12 套件门禁保持全绿，福建/北京真实语料要素级基线不变。

## 2. 待办

| 优先级 | 事项 | 下一步动作（可直接执行） | 验收标准 | 阻塞/依赖 |
|---|---|---|---|---|
| P0 | **历史提交手机号清理**（已入 git 历史并已推送，破坏性操作） | 业主批准后另开会话用 `git filter-repo` 清理并协调强制推送与通知；本会话未做任何 rewrite | 业主书面批准 + 历史扫描 SEC-07=0 | 待业主批准 |
| P1 | **Gen3 剩余未修项**（v3.2 F-13 DIV 歧义、F-23 下行解码、F-31/F-32 加报、F-34/F-35 发送器、F-36 YAML、F-40 Web 上限、F-41 feed；F-02 旧方言正文；F-03/F-05 家族） | 按 `sl651-toolkit/docs/fix_report_v1.6.0.md` §2 排期 Batch 2；先补数值级红测再改实现 | `bash scripts/check.sh` 全绿 + 新增回归；v3.2 对应条目复验 | 排期中 |
| P2 | 架构项 `A-1`（共享模型/分层）、`A-3/F-24`（缓冲/告警上限）、`T-04`（pyproject 打包） | 按 v3.2 §八 P1/P2 排期 | 新一轮审计通过 | 长期 |
| P2 | SEC-09 误报（18 处） | 不动业务代码；向治理侧反馈 `check_secrets` 对 `password`/`key` 赋值与函数调用的误报 | 治理侧规则调优后该仓 exit 0 | 治理仓负责 |
| P3 | 三代报告待复核 4 条（ASCII 下行地址、`_find_valid_start` 误杀、53H/A1H 标签、`innerHTML` 转义） | 收集可执行复现样例后再判定；无样例不纳入修复 | 复现成功/明确不成立 | 待补证据 |

## 3. 决策与坑

以下记录本批修复（v1.6.0）的关键取舍与已踩的坑；新坑按行追加。

### 3.1 最近决策

| ID | 决策 | 原因 | 记录位置 |
|---|---|---|---|
| D-2026-12-02-1 | SL427 时钟/切换记录的「星期月」按表12/表32：D7~D5 星期 + D4~D0 月 BCD | 规约正文明确；编码 10~12 月必须 BCD，解码须剥星期位 | `fix_report_v1.6.0.md`、`audit_review_v3.3.md` |
| D-2026-12-02-2 | `_is_fill` 只用于 BCD 测量值/时序字段；BIN 位图/计数/码长不判缺测 | 0xAA/0xFF 是合法位图/计数值（60H 170s、5DH 计数） | 同上 |
| D-2026-12-02-3 | 45H 保留既有“全 AA/FF=缺测”语义，只修“填充时仍告警保留位”矛盾 | v1.3.2/v2.4 已确立缺测语义；报告要求移除 AA 拦截不采纳 | `audit_review_v3.3.md` §2.2 |
| D-2026-12-02-4 | 脱敏收敛到 `sl651/redact.py`，CLI/Web 共用；库 API `to_dict()` 保持原始值 | 展示边界统一，避免改公共 API 行为；使 CONTRACTS INV-8 成真 | `CONTRACTS.md` INV-8 |
| D-2026-12-02-5 | 引擎 `start()` 改为阻塞直到 stop/致命错误；重复 start 抛 `RuntimeError`；SendError 向上抛 | 修复“停不下来/双发/永久空转”；CLI 以非零退出告警 | `simulator/engine.py` |
| D-2026-12-02-6 | 版本升至 1.6.0（未发版） | 本批含行为变更（更严格校验/CLI 输出/解码语义），按 SemVer 升 minor | `VERSION`、`CHANGELOG` |
| D-2026-12-02-7 | 三代报告中与 v3.2 重复的 21 条不重复修复/不重复计费 | 复核去重；避免按重复清单重复排期 | `audit_review_v3.3.md` §2 |

### 3.2 坑（隐性知识，最重要）

| 症状 | 触发条件 | 原因 | 规避/解决 | 状态 |
|---|---|---|---|---|
| `pytest tests` 通过但 `run_all.py` 失败（或反之） | 两套入口口径不同 | `test_round1_blindspots` 历史用 `FAILURES` 列表汇总；pytest 下不抛错（T-06） | 已改为 assert；Gate 仍以 `bash scripts/check.sh`（12 套件）为准 | 已修 |
| 均匀报 `0x31` 把“时间步长码 04H”后的要素重复组当新标识符/或把 04 当重复组 | 解析 0x31 | 表30 结构：时间步长码 + 要素标识符组 + 重复数据组；04H 是单值参数 | 04H 不参与重复组消费；其余按组长度无条件消费（单重复要素） | 已修（单要素限制保留） |
| `mqttx` 返回 0 但 broker 不可达 | MQTT 模式 | mqttx CLI 行为 | 解析 stdout/stderr 错误标记；缺失/鉴权失败仍抛 SendError | 已修 |
| `interval` 为 NaN 时子线程 100% CPU | `--interval nan` 或 YAML NaN | `nan <= 0` 为 False 绕过校验；`int(nan)` 抛错→循环无等待 | 校验 `math.isfinite`；引擎 add_station 一并拒绝 | 已修 |
| `python tools/decode_cli.py` 输出单位重复 | SL651 文本模式 | `display_value` 已含单位，表格又单列单位 | 已改为数值列不带单位 | 已修 |
| 雨天结束后晴天雨量继续上涨 | 模拟器雨量站 | 结束 tick 后仍被 gauss 扰动留下非零强度 | 结束分支不扰动；无雨时强度归零 | 已修 |
| 本机 Python 3.14 vs CI 3.10~3.12 | 本地/CI 差异 | CI 矩阵未含 3.14 | 以 CI 矩阵为准；升级属 v3.2 T-03 | 未修 |
| `check_secrets` 报 SEC-09 但内容是代码 | 扫描 `decoder.py`/`simulate_cli.py` | 规则把 password/key 赋值与函数调用误报 | 不改业务代码；回执/报告单列“误报” | 待治理侧调优 |

## 4. 验证命令

```bash
# 本地门禁（= CI 命令；改完必跑，预计 1~2 分钟）
bash scripts/check.sh; echo "check_exit=$?"
# 期望：exit 0，末行“12/12 个套件全部通过”

# pytest 全量（本批新增 17 项回归，预计 5 秒）
cd sl651-toolkit && python3 -m pytest -q tests
# 期望：202 passed

# 解码/脱敏冒烟（49H 修改密码：旧/新密码应显示 ****）
cd sl651-toolkit && python3 tools/decode_cli.py sl651 --hex \
  "7E7E1234567890011111498010020000261201204209031011110310ABCD05346A"
# 期望：elements 中“旧密码/新密码”=****；CRC 通过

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
| 本地门禁 | `bash scripts/check.sh` | exit 0，12/12 | 2026-12-02 通过 |
| pytest 全量 | `python3 -m pytest -q tests` | 202 passed | 2026-12-02 通过 |
| 福建/北京语料 | `python3 tools/decode_cli.py sl651 --file examples/fujian_messages.txt` | 23 条 CRC + 要素级基线通过 | 2026-12-02 通过（含在门禁） |
| 脱敏冒烟 | 49H 帧解码（见上） | 旧/新密码 `****` | 2026-12-02 通过 |
| 引擎生命周期 | `pytest tests/test_simulator_integration.py -k lifecycle` | stop 后线程退出、二次 start 抛错、SendError 上抛 | 2026-12-02 通过 |
| 文档漂移 | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 0 漂移 | 2026-12-02 通过 |

## 5. 下一步第一个动作

**动作**：新建 Batch 2 修复会话，按 `sl651-toolkit/docs/fix_report_v1.6.0.md` §2 从 **v3.2 F-13（SL427 DIV 重组歧义标记）** 开始：先为“陈旧高分片 + 新末片拼成 `crc_ok=True`”补一个红测（`tests/test_sl427_multiframe.py`），再在 `sl427/decoder.py` 增加 `reassembly_ambiguous`/置信度标记并禁止歧义组 `crc_ok=True`。

**为什么是它**：Gen3 剩余 P1 中唯一会静默产出错误水文数据的项；修完再进入 F-23 下行解码能力项。

**做完后的预期状态**：`bash scripts/check.sh` 与 `pytest -q tests` 全绿且新增红测转绿；`sl651-toolkit/docs/fix_report_v1.6.0.md` §2 勾掉对应条目，HANDOVER 第 2 节同步更新。

**如果做不下去**：若规约无法给出报文世代标识，则按 v3.2 建议实现可配置 `strict_reassembly`（默认丢弃歧义组并记结构化错误），并在 CONTRACTS 已知限制保留“协议层不可完全判定”的说明。

---

## 交接自检（结束会话前逐项确认）

- [x] 第 1 节的时间、版本、分支、验证结果是刚才真实跑出来的，不是记忆。
- [x] 第 2 节 P0 条目已写清阻塞原因与责任人（历史清理待业主批准；其余为排期）。
- [x] 新踩的坑已写入第 3.2 节，正在处理的坑标注状态。
- [x] 第 4 节命令复制即可运行，不含未定义变量。
- [x] 第 5 节只留一个动作（F-13 DIV 歧义红测先行）。
- [x] audit-round / audit-baseline 已更新（治理首轮 + 代码审计复核 v3.3 双指针）。
