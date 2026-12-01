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

### 新增

- 新增仓根 B 档文档包 `AGENTS.md`/`HANDOVER.md`/`CHANGELOG.md`/`CONTRACTS.md`/`docs/README.md`（P2-D1-01/02/03/04/06；影响：接手入口与治理检查；验证：`python3 scripts/audit_projects.py --projects SL651 --no-write --skip-size --fail-on none`）
- 新增仓根 `VERSION`（`1.5.1`）作为版本唯一源（P2-D8-01；影响：版本声明/发版；验证：`check_drift.py --projects SL651` 0 版本漂移）
- 新增本地门禁 `scripts/check.sh`，复用 CI 同一条命令运行全部 12 个测试套件（P2-D5-01/TST-14；影响：提交前自检；验证：`bash scripts/check.sh` → exit 0）
- 新增 `audit/r01/AUDIT-RECEIPT.md`：W1 首轮审计整改回执（审计留痕；验证：`git log -1 --format=%H -- audit/r01/AUDIT-RECEIPT.md` 等于 HEAD）
- 新增 `sl651-toolkit/audit/audit_report_v3.2.md` 入库：Gen3 自审计 P0×8/P1×8 报告原样提交（P1-D10-01；影响：修复输入与发版阻断依据；验证：`git ls-files sl651-toolkit/audit/audit_report_v3.2.md` 非空）

### 变更

- 根 `README.md` 按九段式重写：套件计数 10→12、测试入口统一 `run_all.py`、状态行版本改为指向 `VERSION`、移除根级目录树中的 `行业规范/`（P2-D1-05/P2-D8-01；影响：新接手入口；验证：`check_drift.py --projects SL651` 0 漂移）
- 文档版本声明指针化：`sl651-toolkit/README.md` 标题、`sl651-toolkit/docs/project.md` 头部、`sl651-toolkit/docs/handoff_main.md` 头部的版本号改为指向仓根 `VERSION`（P2-D8-01；验证：`check_drift.py` 0 版本漂移）
- `sl651-toolkit/docs/handoff_main.md`/`handoff_test.md`/`handoff_audit.md` 顶部各加一行“已收编，现行交接见根 `HANDOVER.md`”指针，正文不删不改（P2-D1-02/DOC-19；验证：人工核对 + `check_links.py --root .` 无断链）
- `.gitignore` 追加凭据/密钥忽略规则（`.env*`、`*.pem`、`*.key`、凭据类 JSON 等），保留既有 `行业规范/` 规则（GIT-01；影响：防误提交；验证：`audit_projects.py` gitignore pass）
- `sl651-toolkit/audit/audit_index.md` 追加 v3.2 报告索引行（P2-D1-03/P1-D10-01；影响：审计留痕可检索；验证：`grep audit_report_v3.2 sl651-toolkit/audit/audit_index.md`）

### 修复

- 根 `README.md` 文档漂移：套件计数（10→12）、测试入口（`tests/test_sl651.py`→`tests/run_all.py`）、本地目录 `行业规范/` 标注为“不入库的本地可选目录”（P2-D1-05；验证：`check_drift.py --projects SL651` 0 漂移）
- 历史审计/验收记录与测试夹具中的 11 位手机号改为占位号 `13800138000`（仅号码→占位最小替换，不改结论/编号/日期；P0-D7-01；验证：`check_secrets.py --path . --fail-on high` SEC-07=0）

### 移除

- 无（本次整改不删除任何业务文件或历史审计报告）。

### 废弃

- 无（历史交接文档 `handoff_*.md` 标记“已收编”但保留原位，不废弃）。

### 安全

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
