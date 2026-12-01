# SL651 水文规约工具包 交接文档（HANDOVER）

> 文档ID：`SL651-HO-001`｜状态：生效｜归属：主会话｜生效：`2026-12-02`
> 更新：`2026-12-02 07:25`｜更新者：代码修复会话（DSH）｜会话类型：编码修复（Batch 2，Gen3 F-13/F-23）
> session-id：`sl651-fix-v1.7.0-2026-12-02`｜goal：修复 Gen3 剩余 P1 中的数据完整性与下行解码能力项
> audit-round：`1`｜audit-baseline：`/Users/wainshine/Workman/yiAgent/reports/audits/SL651-2026-12-01.md`（代码审计复核见 `sl651-toolkit/audit/audit_review_v3.3.md`）
> 关联：[README](./README.md)、[AGENTS](./AGENTS.md)、[CHANGELOG](./CHANGELOG.md)、[CONTRACTS](./CONTRACTS.md)、[文档地图](./docs/README.md)
> known_gaps（已知缺口）：Gen3 剩余未修项 F-02 旧方言正文、F-03/F-05 家族、F-31/F-32/F-34/F-35/F-36/F-40/F-41、架构项 A-1/A-3/T-04；历史提交手机号清理待业主批准；三代报告 4 条待复核。逐条见第 2 节与 `sl651-toolkit/docs/fix_report_v1.7.0.md` §2。

## 1. 状态快照

| 项 | 值 |
|---|---|
| 当前版本 | `1.7.0`（唯一源：仓根 `VERSION`；包内 `sl651/__init__.py.__version__` 已同批同步；**未打 tag、未发版**） |
| Git 分支 / HEAD | `main` / Batch 1 后基线 `2abee08`；本批提交后的 HEAD 见 `git log --oneline -4` |
| 未提交改动 | 无（收工时 `git status --porcelain` 为空；无残留过程文件） |
| 版本域 | 产品版本 |
| 最近一次验证 | `bash scripts/check.sh` → 12/12 通过；`python3 -m pytest -q tests` → **206 passed**（2026-12-02 07:22，本机 Python 3.14.2） |
| 已知失败/报错 | 无（治理侧 `check_secrets --fail-on high` 仍有 18 处 SEC-09 误报，见第 2 节 P2） |
| 后台任务 | 无 |
| 环境状态 | 本机 Python 3.14.2；PyYAML、flask 已安装；MQTT 模拟需系统 `mqttx` CLI（非必需） |

**未提交改动明细**：

```text
（无；收工时 git status --porcelain 为空）
```

**最近完成的事**（最多 5 条，按时间倒序）：

1. **Batch 2 修复（v1.7.0）**：v3.2 F-13 分帧重组歧义防护（`reassembly_ambiguous`/`crc_scope` 字段、到达间隔/跨度阈值、`strict_reassembly` 模式）；F-23 SL427 下行帧结构化回显（参数/控制/配置/查询/链路检测 + AUX PW/Tp）；F-21 重组 CRC 语义不再伪装整帧通过。
2. CLI/Web 重组展示与脱敏：显示「分片逐片通过 / 歧义不可信」；下行「新密码」「密码PW」默认 `****`。
3. 测试：新增 4 组回归（歧义标记、严格模式、下行解码、下行脱敏/展示），202 → **206 passed**；12 套件门禁保持全绿。
4. 契约同步：CONTRACTS 新增 INV-10（重组 CRC 语义）、已知限制移除已闭环 F-13/F-23、变更记录 1.7.0。
5. 版本升至 `1.7.0`（`VERSION` + `sl651/__init__.py` + toolkit README + CHANGELOG 同批，未发版）。

## 2. 待办

| 优先级 | 事项 | 下一步动作（可直接执行） | 验收标准 | 阻塞/依赖 |
|---|---|---|---|---|
| P0 | **历史提交手机号清理**（已入 git 历史并已推送，破坏性操作） | 业主批准后另开会话用 `git filter-repo` 清理并协调强制推送与通知；本会话未做任何 rewrite | 业主书面批准 + 历史扫描 SEC-07=0 | 待业主批准 |
| P1 | **Batch 3 候选**：v3.2 `F-02` 旧双 `01 01` 方言正文解析（elements 为空）；`F-03/F-05` 家族（`f_len==0` 静默截断、40H/42H A 开头 HEX、编码器容器形状） | 按 `sl651-toolkit/docs/fix_report_v1.7.0.md` §2 排期；先补红测再改实现 | `bash scripts/check.sh` 全绿 + 新增数值级回归 | 排期中 |
| P1 | 模拟器剩余项：F-31/F-32 加报单点与重复引导符、F-34 TcpSender 断线状态机、F-35 发送失败统计、F-36 YAML schema | 按 v3.2 §八 P1 排期 | 复验通过 | 排期中 |
| P2 | Web `F-40/S-6`（输入上限、错误处理/CSP）、CLI `F-39/F-41`（退出码语义、feed 多包） | 按 v3.2 排期 | 复验通过 | 排期中 |
| P2 | 架构项 `A-1`（共享模型/分层）、`A-3/F-24`（缓冲/告警上限）、`T-04`（pyproject 打包） | 按 v3.2 §八 P1/P2 排期 | 新一轮审计通过 | 长期 |
| P2 | SEC-09 误报（18 处） | 不动业务代码；向治理侧反馈规则误报 | 治理侧规则调优后 exit 0 | 治理仓负责 |
| P3 | 三代报告待复核 4 条（ASCII 下行地址、`_find_valid_start` 误杀、53H/A1H 标签、`innerHTML` 转义） | 收集可执行复现样例后再判定；无样例不纳入修复 | 复现成功/明确不成立 | 待补证据 |

## 3. 决策与坑

以下记录 v1.7.0 的关键取舍与已踩的坑；新坑按行追加。

### 3.1 最近决策

| ID | 决策 | 原因 | 记录位置 |
|---|---|---|---|
| D-2026-12-02-8 | 分帧重组歧义默认「标记不丢弃」（`crc_ok=False`+`reassembly_ambiguous=True`），提供 `strict_reassembly=True` 丢弃 | 协议无报文标识，丢弃会静默丢数；标记让下游可审计选择 | `fix_report_v1.7.0.md`、CONTRACTS INV-10 |
| D-2026-12-02-9 | 歧义阈值默认 2s（分片间隔）/30s（组内跨度），可构造器配置 | 正常多帧在同一突发内（毫秒级）；陈旧组明显超阈；留可配空间 | `sl427/decoder.py` 构造器 |
| D-2026-12-02-10 | 下行解码范围：参数 10H~31H、控制 90H~96H、配置 A0H~A2H、查询 50H~65H、链路 02H；未实现 AFN 保留原始字节 + warning | 覆盖附录 B 有明确字段表的命令；40H~4FH 等无字段表不臆造 | `fix_report_v1.7.0.md`、CONTRACTS §8 |
| D-2026-12-02-11 | 下行 AUX 按族处理：参数/控制/配置帧 AUX=PW(2)+Tp(7)；查询帧与 02H 无 AUX | 附录 B 各表 AUX 列；编码器同口径 | `sl427/decoder.py` `_DOWNLINK_AUX9_AFNS` |
| D-2026-12-02-12 | 版本升至 1.7.0（未发版） | 新增能力 + `crc_ok` 语义修正属可感知变更 | `VERSION`、`CHANGELOG` |

### 3.2 坑（隐性知识，最重要）

| 症状 | 触发条件 | 原因 | 规避/解决 | 状态 |
|---|---|---|---|---|
| 分帧重组消息 `crc_ok=True` 但数据错 | 丢包/重放/跨报文交错 | 协议无报文标识，{1..max} 齐即判完整 | 到达间隔/跨度阈值判歧义；默认标记不可信、严格模式丢弃 | 已缓解（协议层残余） |
| 重组报文显示「CRC 0x00/0x00 通过」 | CLI/Web 展示 | `crc_calc/crc_recv` 对重组报文无意义 | 新增 `crc_scope="fragment"`，展示改为「分片逐片通过/不可信」 | 已修 |
| 下行帧 elements 只有「下行报文」一条 | 解码下行参数/控制帧 | 旧实现下行直接返回摘要 | 已实现结构化回显；`下行报文` 摘要仍保留在首位 | 已修 |
| 下行 AUX 被误当数据域 | 解析 10H~4FH/90H~A2H 下行帧 | 这些帧按附录 B 含 PW(2)+Tp(7) | 按 `_DOWNLINK_AUX9_AFNS` 先剥尾部 9B 再解析 D | 已修 |
| 分帧歧义测试需控制时序 | 单元测试 | 阈值基于 `time.monotonic()` | 测试用 `reassembly_gap_s=0.05` + `time.sleep(0.12)` | 已处理 |
| 旧双 `01 01` 方言帧解析结果不稳定（空要素或垃圾要素） | 测试/现场旧报文 | 二进制正文被当 ASCII 解析，结果受帧内随机流水号字节影响 | 测试只断言“不解出正确 39H 要素”；修复 F-02 时改数值断言 | 未修（Batch 3） |
| 本机 Python 3.14 vs CI 3.10~3.12 | 本地/CI 差异 | CI 矩阵未含 3.14 | 以 CI 矩阵为准；升级属 v3.2 T-03 | 未修 |
| `check_secrets` 报 SEC-09 但内容是代码 | 扫描 `decoder.py`/`simulate_cli.py` | 规则把 password/key 赋值与函数调用误报 | 不改业务代码；单列“误报” | 待治理侧调优 |

## 4. 验证命令

```bash
# 本地门禁（= CI 命令；改完必跑，预计 1~2 分钟）
bash scripts/check.sh; echo "check_exit=$?"
# 期望：exit 0，末行“12/12 个套件全部通过”

# pytest 全量（含分帧歧义/下行解码回归，预计 6 秒）
cd sl651-toolkit && python3 -m pytest -q tests
# 期望：206 passed

# 分帧歧义专项（快速）
cd sl651-toolkit && python3 tests/test_sl427_multiframe.py
# 期望：含“重组歧义标记 + crc_ok=False OK”“严格模式丢弃歧义组 OK”

# 下行解码冒烟（设置时钟：应回显时钟/PW/Tp）
cd sl651-toolkit && python3 - <<'PY'
from datetime import datetime
from sl427 import SL427Encoder, SL427Decoder, encode_address
enc = SL427Encoder(encode_address())
r = SL427Decoder().decode(enc.build_set_clock(datetime(2026,5,2,10,20,30)))
print([(e.name, e.value) for e in r.elements])
PY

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
| pytest 全量 | `python3 -m pytest -q tests` | 206 passed | 2026-12-02 通过 |
| 分帧歧义 | `python3 tests/test_sl427_multiframe.py` | 歧义标记/严格模式均通过 | 2026-12-02 通过 |
| 下行解码 | 见上「下行解码冒烟」 | 设置时钟/充值/水质/密码等字段回显 | 2026-12-02 通过 |
| 文档漂移 | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 0 漂移 | 2026-12-02 通过 |

## 5. 下一步第一个动作

**动作**：新建 Batch 3 修复会话，从 **v3.2 F-02（旧双 `01 01` 方言正文解析）** 开始：先在 `tests/test_sl651_multipacket.py::test_legacy_ascii_feed_and_garbage_resync` 把当前“锁定的空 elements 现状断言”改为**期望非空 + 数值级断言并跑红**，再在 `sl651/decoder.py` 按帧首字节区分「规范 ASCII（单 SOH）」与「旧双 SOH 方言（二进制正文）」。

**为什么是它**：Gen3 剩余 P1 中唯一仍会“成功解码为空要素”导致静默数据丢失的项；F-13/F-23 已闭环。

**做完后的预期状态**：`bash scripts/check.sh` 与 `pytest -q tests` 全绿且新增数值断言转绿；`fix_report_v1.7.0.md` §2 勾掉 F-02，HANDOVER 第 2 节同步。

**如果做不下去**：若旧方言正文结构无法从现有语料确认，则保留 `encoding="LEGACY"` + 显式 `UnsupportedFeatureError`（拒绝解析而非空要素），并在 CONTRACTS 已知限制说明；不得继续静默返回空要素。

---

## 交接自检（结束会话前逐项确认）

- [x] 第 1 节的时间、版本、分支、验证结果是刚才真实跑出来的，不是记忆。
- [x] 第 2 节 P0 条目已写清阻塞原因与责任人（历史清理待业主批准；其余为排期）。
- [x] 新踩的坑已写入第 3.2 节，正在处理的坑标注状态。
- [x] 第 4 节命令复制即可运行，不含未定义变量。
- [x] 第 5 节只留一个动作（F-02 旧方言红测先行）。
- [x] audit-round / audit-baseline 已更新（治理首轮 + 代码审计复核 v3.3 双指针）。
