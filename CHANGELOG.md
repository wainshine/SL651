# 变更日志（CHANGELOG）

> 归属：主会话｜格式：Keep a Changelog 中文版｜版本语义：SemVer｜版本唯一源：仓根 `VERSION`（本文件不定义当前版本）
> 关联：[README](./README.md)、[CONTRACTS](./CONTRACTS.md)、[HANDOVER](./HANDOVER.md)、[AGENTS](./AGENTS.md)

## 条目格式（写之前先读）

- 每条一行，格式：`- <动词> <对象>（问题/规则 ID；影响：<范围>；验证：<命令或测试名>）`
- 动词只用：**新增 / 变更 / 修复 / 移除 / 废弃 / 安全**（对应下方六个分组）。
- 一条变更只讲一件事；不写“优化代码”“更新依赖”这类无信息量条目。
- 条目必须可追溯：无问题 ID 的写 commit 短哈希；本次 W1 整改以“验证命令”追溯。
- 已发布版本的内容永不删改；发现写错时在“未发布”区新增修正条目并说明。

## [未发布]

> review-1213 存量项目自服务治理（自审，不替代 L2）；回执：`audit/review-1213/AUDIT-RECEIPT.md`。

### 变更

- 建立 review-1213 自审回执：自审 9 项（闭环 6、部分完成 2、未整改 1），含门禁证据、未闭环卡点与 SEC-01 误报分类；2026-12-14 收口补充 A-08/A-09（review-1213 A-01~A-09；影响：审计/交接文档；验证：`python3 ../yiAgent/scripts/project_selfcheck.py --project SL651 --json`）
- `HANDOVER.md` 刷新到 review-1213 轮次/基线（`review-1213` / `65d6575`），状态快照、待办、坑与验证命令同步（review-1213 A-03；验证：`python3 ../yiAgent/scripts/check_handover.py --projects SL651`）
- `docs/README.md` 文档地图登记 `audit/review-1213/AUDIT-RECEIPT.md`，回执路径约定改为 `audit/<轮次>/`（review-1213 A-04；验证：`python3 ../yiAgent/scripts/check_links.py --root .`）
- `AGENTS.md` 文档头补 v1.1，自检项规则号从已并入的 SEC-07/SEC-09 改为 SEC-01，并补 `project_selfcheck.py` 命令（review-1213 A-07；验证：`grep -n "SEC-01" AGENTS.md`）
- `.gitignore` 按模板补齐系统/编辑器/Python 缓存与凭据常用项（review-1213 A-06；验证：`git check-ignore -v .DS_Store`）
- `AGENTS.md` v1.2：Git 边界改为只禁 `pull`/`push`/`reset`/`checkout`/改历史；本地 `add`/`commit` 允许（作者 `yiAgent <yiAgent@local>` + `AI-Harness`/`AI-Model` trailer）；不要求 GitHub CLI，GitHub Desktop 可用；`pull` 不是 commit 前置（review-1213 A-09；验证：`grep -n "Git 边界" AGENTS.md`）
- review-1213 未闭环收口（2026-12-14）：A-01 历史 PII 影响面登记、A-02 排除工具缺口实测、A-08 历史轻量 tag 决策请求（review-1213 A-01/A-02/A-08；影响：AGENTS/HANDOVER/回执；验证见回执 §7）

### 安全

- 隐私口径修正：`[1.6.0]` 安全条目中的占位测试号改为打码描述（仅号码字面量→打码，不改“号码→占位”事实与结论；review-1213 A-02；验证：`python3 ../yiAgent/scripts/check_secrets.py --path . --fail-on high` 不再把该行计为完整号码）
- 工作区 SEC-01 26 处 high 逐条核实为误报/已裁定测试假号：19 处协议 `password` 字段/代码表达式/历史报告代码示例 + 7 处 `1380*****00` 测试假号（业主 D-030 同类裁定）；未改业务代码、未改历史报告结论，门禁仍红待治理侧修正规则（review-1213 A-02；证据见回执 §3）
- A-01 影响面登记：历史 `1381*****78` 7 处/5 文件位于 `cf0c2d1`、`9134cf5`（`origin/main` 可达，远端 `github.com/wainshine/SL651`）；未删除、未轮换、未清理历史，待业主书面批准（review-1213 A-01；验证：`python3 ../yiAgent/scripts/check_secrets.py --path . --history --json`）
- A-02 排除口径：`project_selfcheck` 无 `--exclude`（实测 exit 2）；`check_secrets --exclude` 仅排历史文档后仍 15 处，不整文件排除代码/测试以免掩盖真实 key（review-1213 A-02；证据见回执 §3/§7）
- A-08 历史 tag：13 个均为 lightweight（`v1.2.1`~`v1.5.1`，0 annotated），与 VER-12 不符；未移动/删除，待业主决策（review-1213 A-08；验证：`git for-each-ref refs/tags --format='%(refname:short) %(objecttype)'`）

## [1.7.0] - 2026-12-02

> Batch 2：v3.2 F-13（分帧重组歧义）与 F-23（SL427 下行帧解码）。版本 1.7.0，未打 tag/未发版。

### 新增

- SL427 分帧重组歧义防护：`DecodedMessage.reassembly_ambiguous`/`crc_scope` 字段；分片到达间隔/组内跨度超阈值（默认 2s/30s，可构造器配置）判定歧义，歧义组 `crc_ok=False` 并告警；`strict_reassembly=True` 直接丢弃歧义组并写 `errors`（v3.2 F-13；验证：`test_sl427_multiframe.py::test_reassembly_ambiguity_marked`、`test_strict_reassembly_drops_ambiguous`）
- SL427 下行帧结构化回显：参数设置（10H~31H）、控制命令（90H~96H）、配置（A0H~A2H）、查询（50H~65H）与链路检测（02H）；AUX PW(2B)+Tp(7B) 按附录 B 族剥离回显（v3.2 F-23；验证：`test_spec_conformance.py::test_sl427_downlink_decode_spec`、`test_sl651.py::test_sl427_downlink`）
- CLI/Web 展示：重组报文显示「分片逐片通过 / 歧义不可信」，不再显示 0x00/0x00 的伪 CRC；`data_len` 对重组报文标注为「重组数据长度」（v3.2 F-21；验证：`test_protocol_contracts.py::test_sl427_downlink_redaction_and_display`）

### 变更

- `SL427Decoder` 构造器新增 `strict_reassembly`、`reassembly_gap_s`、`reassembly_span_s`；默认非严格（标记而非丢弃），严格模式用于“宁可少给不可错给”场景
- `DecodedMessage.to_dict()` 新增 `crc_scope`、`reassembly_ambiguous` 键（新增键 = 兼容）
- 契约：CONTRACTS 新增 INV-10（重组 CRC 语义）、§2 输出补下行结构化、已知限制移除已闭环的 F-13/F-23 并保留残余歧义说明（验证：`check_drift.py --projects SL651` 0 漂移）
- 版本号升至 1.7.0（`VERSION` 与 `sl651/__init__.py` 同批；未发版）

### 修复

- v3.2 F-13：陈旧高分片 + 新末片不再静默拼成 `crc_ok=True` 的错误报文；歧义组标记不可信（默认）或直接丢弃（严格模式）
- v3.2 F-23：SL427 下行命令帧不再只有「下行报文」摘要，关键字段/密码/时间标签可回显并纳入脱敏（密码类要素默认遮蔽）
- v3.2 F-21：重组报文不再以 `crc_calc=0/crc_recv=0` 伪装“整帧 CRC 通过”，改用 `crc_scope="fragment"` + 逐片校验语义展示

### 安全

- 下行修改密码/设置命令中的「新密码」「密码PW」要素在 CLI/Web 默认显示为 `****`（验证：`test_protocol_contracts.py::test_sl427_downlink_redaction_and_display`）


## [1.6.0] - 2026-12-02

> 本轮为三代代码审计复核后的 Batch 1 修复（`sl651-toolkit/audit/audit_review_v3.3.md`、
> `sl651-toolkit/docs/fix_report_v1.6.0.md`）。测试由 185 → 202 项（pytest），门禁 12/12。

### 新增

- 新增统一脱敏模块 `sl651/redact.py`（CLI/Web 共用：站址/密码 + elements 密码/地址类要素）（三代报告复核 A-03；影响：CLI/Web JSON/文本输出；验证：`test_protocol_contracts.py::test_redact_shared_module`、`test_web_api`）
- 新增仓根 B 档文档包 `AGENTS.md`/`HANDOVER.md`/`CHANGELOG.md`/`CONTRACTS.md`/`docs/README.md`（P2-D1-01/02/03/04/06；影响：接手入口与治理检查；验证：`python3 scripts/audit_projects.py --projects SL651 --no-write --skip-size --fail-on none`）
- 新增仓根 `VERSION`（`1.5.1`）作为版本唯一源（P2-D8-01；影响：版本声明/发版；验证：`check_drift.py --projects SL651` 0 版本漂移）
- 新增本地门禁 `scripts/check.sh`，复用 CI 同一条命令运行全部 12 个测试套件（P2-D5-01/TST-14；影响：提交前自检；验证：`bash scripts/check.sh` → exit 0）
- 新增 `audit/r01/AUDIT-RECEIPT.md`：W1 首轮审计整改回执（审计留痕；验证：`git log -1 --format=%H -- audit/r01/AUDIT-RECEIPT.md` 等于 HEAD）
- 新增 `sl651-toolkit/audit/audit_report_v3.2.md` 入库：Gen3 自审计 P0×8/P1×8 报告原样提交（P1-D10-01；影响：修复输入与发版阻断依据；验证：`git ls-files sl651-toolkit/audit/audit_report_v3.2.md` 非空）

### 变更

- 契约收窄与补齐：`CONTRACTS.md` 明确模拟器当前仅 SL651 帧流、INV-8 覆盖 elements 敏感要素、已知限制按已修/未修重排（三代报告复核 A-03/A-07；验证：`check_drift.py --projects SL651` 0 漂移）
- 版本号升至 1.6.0（`VERSION` 与 `sl651/__init__.py` 同批更新；未打 tag/未发版，发版仍由业主签字）
- 根 `README.md` 按九段式重写：套件计数 10→12、测试入口统一 `run_all.py`、状态行版本改为指向 `VERSION`、移除根级目录树中的 `行业规范/`（P2-D1-05/P2-D8-01；影响：新接手入口；验证：`check_drift.py --projects SL651` 0 漂移）
- 文档版本声明指针化：`sl651-toolkit/README.md` 标题、`sl651-toolkit/docs/project.md` 头部、`sl651-toolkit/docs/handoff_main.md` 头部的版本号改为指向仓根 `VERSION`（P2-D8-01；验证：`check_drift.py` 0 版本漂移）
- `sl651-toolkit/docs/handoff_main.md`/`handoff_test.md`/`handoff_audit.md` 顶部各加一行“已收编，现行交接见根 `HANDOVER.md`”指针，正文不删不改（P2-D1-02/DOC-19；验证：人工核对 + `check_links.py --root .` 无断链）
- `.gitignore` 追加凭据/密钥忽略规则（`.env*`、`*.pem`、`*.key`、凭据类 JSON 等），保留既有 `行业规范/` 规则（GIT-01；影响：防误提交；验证：`audit_projects.py` gitignore pass）
- `sl651-toolkit/audit/audit_index.md` 追加 v3.2 报告索引行（P2-D1-03/P1-D10-01；影响：审计留痕可检索；验证：`grep audit_report_v3.2 sl651-toolkit/audit/audit_index.md`）

### 修复

- 修复 SL427 设置时钟 10~12 月编出非法 BCD 月号（表12 D7~D5 星期 + D4~D0 月 BCD）（audit v3.3；验证：`test_spec_conformance.py::test_sl427_clock_week_month_spec`）
- 修复 SL427 `AFN=51H` 响应未剥离星期高位导致合规时钟显示“无效时间”，并统一时钟/切换记录日历校验（audit v3.3；验证：同上 + `test_sl427_switch_record_month_spec`）
- 修复 SL427 水质参数编码未按位号升序/未拒绝重复 bit 导致解码张冠李戴（v3.2 F-14；验证：`test_sl427_water_quality_order_spec`）
- 修复 SL427 `_parse_signed_bcd` 把非法符号半字节 1H~EH 静默清零为 0（audit v3.3；验证：`test_sl427_signed_bcd_sign_spec`）
- 修复 SL427 `AFN=54H` 误用控制功能码表，改按表23 `RT_KINDS_QUERY` 并与 A0H 一致（v3.2 F-11；验证：`test_sl427_bin_fields_not_fill_spec`、`test_sl427_query_afn.py`）
- 修复 SL427 `AFN=FFxx` 未消费第 2 字节子功能码导致水位等数据整体错位（v3.2 F-10；验证：`test_sl427_ff_sub_afn_spec`）
- 修复 SL427 `_is_fill` 误套用到 BIN 位图/计数/码长（60H 170s/255s、5DH 计数、53/54/A0/A1 位图）吞掉合法值（v3.2 F-12；验证：`test_sl427_bin_fields_not_fill_spec`）
- 修复 SL651 `0x31` 均匀报用“首字节像引导符”启发式导致第 2 组起丢组/错位、负数失效、无告警（v3.2 F-01；验证：`test_sl651_uniform_groups_spec`）
- 修复 SL651 45H 缺测填充时仍告警“保留位非零”的自相矛盾（audit v3.3；验证：`test_sl651_45h_fill_no_reserved_warning_spec`）
- 修复 `SL651Encoder` 站点地址仅校验长度、接受空格生成 4B 畸形帧头（audit v3.3；验证：`test_sl651_encoder_station_addr_spec`）
- 修复 BCD 工具边界：`bcd_to_int` 接受 >1 字节入参静默截断、`int_to_bcd_bytes` 0 字节返回空、微负数编出负零（audit v3.3；验证：`test_bcd_bounds_spec`、`test_negative_zero_spec`）
- 修复 `mqttx` 连接失败仍返回 rc=0 导致模拟器“假成功”（v3.2 F-25；验证：`test_protocol_contracts.py::test_mqttx_false_success`）
- 修复模拟器引擎 `start()` 不可编程停止、重复 start 双发、站点致命错误不上报（v3.2 F-27/F-28；验证：`test_simulator_integration.py::test_engine_lifecycle`）
- 修复 `RainGenerator` 干期幽灵降雨（降雨结束后强度不归零、晴天持续凭空累计）与 300s 间隔按 1 分钟累计的 5 倍偏差（v3.2 F-26；验证：`test_rain_ghost_and_time_step`）
- 修复 `simulate_cli`/引擎对 NaN interval 放行导致子线程 100% CPU 忙循环；`interval` 现拒绝 NaN/inf/≤0（audit v3.3；验证：`test_interval_validation`）
- 修复 `decode_cli`：SL651 文本模式单位重复打印、CRC 失败仍退出 0、错误信息写 stdout（audit v3.3；验证：`test_protocol_contracts.py::test_cli_crc_exit_code`）
- 修复测试假绿：54H 固化错表、充值量零数值断言、有符号水位只断言长度、旧方言只看 CRC、`test_round1_blindspots` 的 FAILURES 在 pytest 下不抛错（v3.2 T-01；验证：`python3 -m pytest -q tests` → 202 passed）
- 根 `README.md` 文档漂移：套件计数（10→12）、测试入口（`tests/test_sl651.py`→`tests/run_all.py`）、本地目录 `行业规范/` 标注为“不入库的本地可选目录”（P2-D1-05；验证：`check_drift.py --projects SL651` 0 漂移）
- 历史审计/验收记录与测试夹具中的 11 位手机号改为占位示例号（打码：`1380*****00`；仅号码→占位最小替换，不改结论/编号/日期；P0-D7-01；当时口径 `SEC-07=0`，现行规则统一为 SEC-01，见 [未发布] 安全条目）

### 移除

- 无（本次整改不删除任何业务文件或历史审计报告）。

### 废弃

- 无（历史交接文档 `handoff_*.md` 标记“已收编”但保留原位，不废弃）。

### 安全

- CLI/Web 统一脱敏：站址/密码 + `elements` 中旧/新密码、密码设置响应、站点/转发站地址、主备信道等敏感载荷默认遮蔽（v3.2 S-1/S-2、CONTRACTS INV-8；验证：`test_web_api`、`test_cli_json_masking`、`test_redact_shared_module`）
- 隐私整改：5 个跟踪文件中 7 处 11 位手机号替换为占位示例号并在同行标注“占位示例号”，工作区 SEC-07 命中清零（P0-D7-01；验证：`python3 ../yiAgent/scripts/check_secrets.py --path . --fail-on high` → SEC-07 计数 0；`--history` 仍有历史命中，历史清理待业主批准，未做 rewrite）
- Gen3 自审计 P0×8/P1×8 已承接进 `HANDOVER.md` `known_gaps`，明确“未闭环、阻断发版”，不冒充已修复（P1-D10-01；验证：`grep -c "known_gaps" HANDOVER.md`）

## [1.5.1] - 2026-11-22

### 修复

- v3.1 审计修复（patch）：41H `0x0D` 采集要素位图定义符按表 D.2 的 A1~A8=8B 口径修正为 `0x40`；41H/43H 下行参数显示语义名称；49H 密码定义符校验；FD FD 兼容口径 warning；死分支清理；测试 12/12 通过（验证：`bash scripts/check.sh`）

### 指针

- v1.5.0 及更早版本的变更历史见 `sl651-toolkit/README.md` §五「版本历史」，本文件不重复。

---

## 约定与指针

| 主题 | 位置 |
|---|---|
| 版本号怎么定（SemVer、tag、发版门禁） | `../yiAgent/docs/03-版本与发布.md`（治理仓，只读） |
| 当前状态 / 待办 / 坑 | [HANDOVER.md](./HANDOVER.md) |
| 对外契约与不变量 | [CONTRACTS.md](./CONTRACTS.md) |
| 协议规格变化 | `sl651-toolkit/docs/project.md` |
| 历史审计与修复报告 | `sl651-toolkit/audit/`、`sl651-toolkit/docs/fix_report_v*.md`（目录级，见 [docs/README.md](./docs/README.md)） |
