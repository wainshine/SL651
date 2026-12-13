# SL651 水文规约工具包 交接文档（HANDOVER）

> 文档ID：`SL651-HO-001`｜状态：生效｜归属：主会话｜生效：`2026-12-02`
> 更新：`2026-12-13 22:05`｜更新者：review-1213 自审会话（DSH）｜会话类型：审计/自服务治理
> session-id：`sl651-review-1213-2026-12-13`｜goal：完成 review-1213 自审→自修→自验并产出回执｜下一步执行者：主会话（Batch 3 编码）
> writer/until：`review-1213 / 2026-12-14 00:00`｜known_gaps：Gen3 剩余 F-02/F-03/F-05/F-31/F-32/F-34/F-35/F-36/F-40/F-41、架构项 A-1/A-3/T-04；P0 历史疑似真实手机号（`1381*****78`，5 文件 7 处）待业主批准清理；SEC-01 工作区扫描 26 处 high 为误报/已裁定测试假号（回执 A-02），未清零
> audit-round：`review-1213`｜audit-baseline：`65d6575`（本轮自审基线 commit，非报告路径）
> 关联：[README](./README.md)、[AGENTS](./AGENTS.md)、[CHANGELOG](./CHANGELOG.md)、[CONTRACTS](./CONTRACTS.md)、[文档地图](./docs/README.md)、[review-1213 回执](./audit/review-1213/AUDIT-RECEIPT.md)

## 1. 状态快照

| 项 | 值 |
|---|---|
| 当前版本 | `1.7.0`（唯一源：仓根 `VERSION`；包内 `sl651/__init__.py.__version__` 已同步；**未打 tag、未发版**） |
| Git 分支 / HEAD | `main` / 回执提交前 `c523607`（自审起点 `65d6575`；提交后以 `git log --oneline -1` 为准；本轮未 push；`origin/main` 落后本地提交） |
| 未提交改动 | 无（回执与文档改动已随本轮提交入库；收工时 `git status --porcelain` 为空） |
| 版本域 | 产品版本 |
| 最近一次验证 | `bash scripts/check.sh` → 12/12 通过；`python3 -m pytest -q tests` → **206 passed**；`project_selfcheck.py --project SL651 --json` → FAIL（仅 `check_secrets`，26 处 high 均逐条核实为误报/已裁定测试假号，见回执 A-02）（2026-12-13，本机 Python 3.14.2） |
| 已知失败/报错 | `check_secrets --path . --fail-on high` exit 1（19 处协议 `password` 字段/代码表达式/历史报告代码示例误报 + 7 处 `1380*****00` 测试假号）；`check_secrets --history` 70 处（含 7 处 `1381*****78` 历史疑似真实号，P0 待业主批准） |
| 后台任务 | 无 |
| 环境状态 | 本机 Python 3.14.2；PyYAML、flask 已安装；MQTT 模拟需系统 `mqttx` CLI（非必需） |

**未提交改动明细**：

```text
（无；回执提交后 git status --porcelain 为空）
```

**最近完成的事**（最多 5 条，按时间倒序）：

1. **review-1213 自审**：按 yiAgent 规范自检（T2/B 文档包、GIT-14、AUD-12/14）→ 自审 7 项（闭环 5、部分完成 2）→ 自修并自验；回执 `audit/review-1213/AUDIT-RECEIPT.md`。
2. **门禁与证据**：`bash scripts/check.sh` 12/12；`pytest -q tests` 206 passed；`check_handover`/`check_drift`/`audit_projects`/`check_links` 全过；`project_selfcheck` 仅 `check_secrets` FAIL（分类见回执）。
3. **文档同步**：HANDOVER 轮次/基线/坑刷新；`docs/README.md` 登记 review-1213 回执；CHANGELOG `[未发布]` 留痕；AGENTS 文档头补 v1.1 并更正 SEC 规则号；`.gitignore` 按模板补齐。
4. **隐私分类**：工作区 SEC-01 26 处逐条核实为协议密码字段/代码表达式/已裁定测试假号；历史 7 处 `1381*****78` 确认在 `origin/main` 历史（`cf0c2d1`/`9134cf5`），本轮未做任何 rewrite。

## 2. 待办

| 优先级 | 事项 | 下一步动作（可直接执行） | 验收标准 | 阻塞/依赖 |
|---|---|---|---|---|
| P0 | **历史疑似真实手机号清理**（`1381*****78`，5 文件 7 处，`cf0c2d1`/`9134cf5`，已 push） | 业主书面批准后另开会话用 `git filter-repo` 清理并协调强制推送与通知；本会话未做任何 rewrite | 业主书面批准 + 历史扫描该号码 0（治理仓例外登记不覆盖本仓历史） | 待业主批准（GIT-06） |
| P1 | **Batch 3**：v3.2 `F-02` 旧双 `01 01` 方言正文；`F-03/F-05` 家族 | 按 `sl651-toolkit/docs/fix_report_v1.7.0.md` §2 排期；先补红测再改实现 | `bash scripts/check.sh` 全绿 + 新增数值级回归 | 排期中 |
| P1 | 模拟器剩余项：`F-31/F-32/F-34/F-35/F-36` | 按 v3.2 §八 P1 排期 | 复验通过 | 排期中 |
| P1 | **SEC-01 工作区扫描误报**（26 处，回执 A-02） | 治理侧修正 `check_secrets.py`：工作区占位/业主裁定例外 + 赋值式凭据校验排除代码表达式与协议字段；本仓不改业务代码、不改历史报告 | `project_selfcheck.py --project SL651` 通过 | 治理仓规则（只读，不在本仓修） |
| P2 | Web `F-40/S-6`、CLI `F-39/F-41` | 按 v3.2 排期 | 复验通过 | 排期中 |
| P2 | 架构项 `A-1`（共享模型/分层）、`A-3/F-24`（缓冲/告警上限）、`T-04`（pyproject 打包） | 按 v3.2 §八 P1/P2 排期 | 新一轮审计通过 | 长期 |
| P3 | 三代报告待复核 4 条（ASCII 下行地址、`_find_valid_start` 误杀、53H/A1H 标签、`innerHTML` 转义） | 收集可执行复现样例后再判定 | 复现成功/明确不成立 | 待补证据 |

## 3. 决策与坑

以下只记录本仓仍生效的取舍与隐性知识；新坑按行追加，历史过程叙事见 CHANGELOG 与审计报告。

### 3.1 最近决策

| ID | 决策 | 原因 | 记录位置 |
|---|---|---|---|
| D-2026-12-13-1 | 不为通过 SEC-01 扫描而重命名协议 `password` 字段/参数或改写历史审计报告代码示例；按误报分类登记并推动治理侧修规则 | 协议“密码”是规范字段，改名破坏 CONTRACTS/API 与可读性；历史报告只追加不改结论；逐仓打补丁违背 docs/14 §14.3.1 第 5 条 | 本文件 §2/§3.2、回执 A-02 |
| D-2026-12-13-2 | 历史 `1381*****78` 不自行 rewrite，待业主书面批准（承接 r01 `P0-D7-01`） | 已推送历史，`git filter-repo`+强制推送属 GIT-06 破坏性操作，须业主批准 | 本文件 §2 P0、回执 A-01 |
| D-2026-12-13-3 | 本轮回执落 `audit/review-1213/AUDIT-RECEIPT.md`，不复用/不覆盖 `audit/r01/` | docs/14 §14.3.1 统一轮次路径；历史 `rNN` 不覆盖 | `docs/README.md` §1/§3、回执 |
| D-2026-12-13-4 | CHANGELOG `[1.6.0]` 中占位测试号改为打码描述，并在 `[未发布]` 留修正条目 | 该版本未打 tag；完整号码字面量会被 SEC-01 工作区扫描计为 P0 且阻断暂存区提交；仅为隐私口径修正，不改事实/结论 | CHANGELOG `[未发布]` 安全 |

### 3.2 坑（隐性知识，最重要）

| 症状 | 触发条件 | 原因 | 规避/解决 | 状态 |
|---|---|---|---|---|
| `project_selfcheck.py` 报 FAIL 但业务门禁全绿 | 在本仓跑自检 | `check_secrets` 统一规则 SEC-01 后，工作区仍把协议 `password=0x...`/`args.password` 表达式和已裁定测试假号 `1380*****00` 计为 high | 逐条核实分类（回执 A-02）；不要用 `--fail-on none` 或改业务代码掩盖；推动治理侧修规则 | 未修（外部依赖） |
| 修改含完整占位测试号的文档后 `git commit` 被 pre-commit 拒绝 | 暂存文件含 `1380...` 完整号码 | pre-commit 用 `check_secrets --staged` 扫暂存文件全文，不认“占位示例号”注释 | 文档中写打码形式；代码/测试夹具保留 11 位数值（扫描误报按 A-02 上报） | 已规避 |
| 提示词/旧笔记里的治理仓路径不存在 | 按 `/Users/wainshine/newAI/yiAgent` 找文件 | 本机为 `workman`，治理仓在 `/Users/wainshine/Workman/yiAgent` | 先跑 `python3 scripts/machine_profile.py` 取 `root`/`repo`；本仓 AGENTS 用相对路径 `../yiAgent` | 已规避 |
| 分帧重组消息 `crc_ok=True` 但数据错 | 丢包/重放/跨报文交错 | 协议无报文标识，{1..max} 齐即判完整 | 到达间隔/跨度阈值判歧义；默认标记不可信、严格模式丢弃 | 已缓解（协议层残余） |
| 重组报文显示「CRC 0x00/0x00 通过」 | CLI/Web 展示 | `crc_calc/crc_recv` 对重组报文无意义 | 新增 `crc_scope="fragment"`，展示改为「分片逐片通过/不可信」 | 已修 |
| 下行帧 elements 只有「下行报文」一条 | 解码下行参数/控制帧 | 旧实现下行直接返回摘要 | 已实现结构化回显；`下行报文` 摘要仍保留在首位 | 已修 |
| 旧双 `01 01` 方言帧解析结果不稳定（空要素或垃圾要素） | 测试/现场旧报文 | 二进制正文被当 ASCII 解析，结果受帧内随机流水号字节影响 | 测试只断言“不解出正确 39H 要素”；修复 `F-02` 时改数值断言 | 未修（Batch 3） |
| 本机 Python 3.14 vs CI 3.10~3.12 | 本地/CI 差异 | CI 矩阵未含 3.14 | 以 CI 矩阵为准；升级属 v3.2 `T-03` | 未修 |

## 4. 验证命令

```bash
# 本地门禁（= CI 命令；改完必跑，预计 1~2 分钟）
bash scripts/check.sh; echo "check_exit=$?"
# 期望：exit 0，末行“12/12 个套件全部通过”

# pytest 全量（预计 6 秒）
cd sl651-toolkit && python3 -m pytest -q tests
# 期望：206 passed

# 分帧歧义专项（快速）
cd sl651-toolkit && python3 tests/test_sl427_multiframe.py
# 期望：含“重组歧义标记 + crc_ok=False OK”“严格模式丢弃歧义组 OK”

# 项目自服务自检（只读；在治理仓执行，GOV_ROOT 指向 Workman 根）
cd /Users/wainshine/Workman/yiAgent && export GOV_ROOT=/Users/wainshine/Workman
python3 scripts/project_selfcheck.py --project SL651 --json
# 期望（本轮基线）：FAIL，仅 check_secrets；26 处 high 分类见 audit/review-1213/AUDIT-RECEIPT.md A-02

# 治理只读检查
python3 scripts/check_handover.py --projects SL651    # 期望：不合格 0
python3 scripts/check_drift.py --projects SL651       # 期望：0 漂移
python3 scripts/check_test_gate.py --projects SL651 --run   # 期望：pass, exit 0
python3 scripts/check_secrets.py --path ../SL651 --fail-on high   # 期望：当前仍 exit 1（误报，见 A-02）
python3 scripts/check_links.py --root ../SL651        # 期望：无断链
```

| 验证项 | 命令 | 期望结果 | 上次结果 |
|---|---|---|---|
| 本地门禁 | `bash scripts/check.sh` | exit 0，12/12 | 2026-12-13 通过 |
| pytest 全量 | `python3 -m pytest -q tests` | 206 passed | 2026-12-13 通过 |
| 分帧歧义 | `python3 tests/test_sl427_multiframe.py` | 歧义标记/严格模式均通过 | 2026-12-02 通过 |
| 下行解码 | 见回执 A-02 证据 | 设置时钟/充值/水质/密码等字段回显 | 2026-12-02 通过 |
| 项目自检 | `project_selfcheck.py --project SL651` | 仅 `check_secrets` FAIL（误报，A-02） | 2026-12-13 FAIL（已知） |
| 文档漂移 | `python3 ../yiAgent/scripts/check_drift.py --projects SL651` | 0 漂移 | 2026-12-13 通过 |

## 5. 下一步第一个动作

**动作**：新建 Batch 3 修复会话，从 **v3.2 F-02（旧双 `01 01` 方言正文解析）** 开始：先在 `tests/test_sl651_multipacket.py::test_legacy_ascii_feed_and_garbage_resync` 把当前“锁定的空 elements 现状断言”改为**期望非空 + 数值级断言并跑红**，再在 `sl651/decoder.py` 按帧首字节区分「规范 ASCII（单 SOH）」与「旧双 SOH 方言（二进制正文）」。

**为什么是它**：Gen3 剩余 P1 中唯一仍会“成功解码为空要素”导致静默数据丢失的项；`F-13/F-23` 已闭环。P0 历史号码清理在业主批准前不得自行 rewrite。

**做完后的预期状态**：`bash scripts/check.sh` 与 `pytest -q tests` 全绿且新增数值断言转绿；`fix_report_v1.7.0.md` §2 勾掉 F-02，HANDOVER 第 2 节同步。

**如果做不下去**：若旧方言正文结构无法从现有语料确认，则保留 `encoding="LEGACY"` + 显式 `UnsupportedFeatureError`（拒绝解析而非空要素），并在 CONTRACTS 已知限制说明；不得继续静默返回空要素。

---

## 交接自检（结束会话前逐项确认）

- [x] 第 1 节的时间、版本、分支、验证结果是刚才真实跑出来的，不是记忆。
- [x] 第 2 节 P0 条目已写清阻塞原因与责任人（历史清理待业主批准；SEC-01 误报待治理仓规则）。
- [x] 新踩的坑已写入第 3.2 节，正在处理的坑标注状态。
- [x] 第 4 节命令复制即可运行，不含未定义变量。
- [x] 第 5 节只留一个动作（F-02 旧方言红测先行）。
- [x] audit-round / audit-baseline 已更新（`review-1213` / `65d6575`；承接 r01 首轮与代码审计复核 v3.3）。
