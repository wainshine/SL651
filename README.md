# SL651 水文规约工具包

> **一句话定位**：《水文监测数据通信规约 SL651-2014》与《水资源监测数据传输规约 SL/T 427-2021》的 Python 编解码工具包，附设备模拟器、解码 CLI 与 Web 解码界面。
>
> **状态行**：版本：见 [`VERSION`](./VERSION)（唯一源）｜阶段：维护中（v1.7.0 修复批次；剩余 Gen3 P1/P2 未闭环，发版由业主签字）｜最后更新：`2026-12-02`｜维护者：主会话
>
> **怎么跑**：`bash scripts/check.sh` 一键跑全部 12 个测试套件（约 1~2 分钟，末行应为 `12/12 个套件全部通过`）。

## 为什么做

- **要解决的问题**：水文/水资源监测现场设备（遥测站）与中心站之间用两套二进制规约通信，报文是 BCD/HEX 或 ASCII 十六进制流，人工对照规约逐字节解析易错、无法回归；联调需要能发真实报文的设备模拟器。
- **现有做法为什么不够**：现场厂商工具通常只支持自家设备、不公开编解码细节，无法自动化测试与二次开发；在线解析工具不能集成进测试与流水线。
- **本项目的取舍**：优先做**可编程、可测试的编解码内核 + 命令行/Web 两种现成入口 + 可注入的模拟器**，不做生产数据平台；协议细节以项目规格 `sl651-toolkit/docs/project.md` 为唯一事实源。

## 这是什么

输入一条 SL651-2014 或 SL/T 427-2021 报文（HEX/BCD 或 ASCII），输出结构化的报头、要素、CRC 与告警；反向可把要素/参数编码成合规报文；模拟器按站点类型周期性生成并发送报文。

| 能力 | 输入 | 输出 | 状态 |
|---|---|---|---|
| SL651 解码（HEX/BCD + 规范 ASCII，含多包 SYN/ETB 流式重组） | 帧 HEX/bytes | `DecodedMessage`（报头/要素/CRC/告警） | 可用 |
| SL651 编码（上行 6 类 + 下行 14 类 + ASCII 编码） | 要素/时间/参数 | 完整帧 bytes | 可用 |
| SL427 解码（AFN 分派、地址方式 1/2、Tp、DIV 分帧重组） | 帧 bytes | `DecodedMessage` | 可用（下行帧仅摘要，见「已知限制」） |
| SL427 编码（自报 5 类 + 参数 17 类 + 查询 17 类 + 控制/配置 10 类） | 参数/数据域 | 完整帧 bytes | 可用 |
| 设备模拟器（水位/雨量/墒情；MQTT/TCP；加报） | CLI 参数或 YAML | 定时报/加报帧流 | 可用（MQTT 发送成功语义有缺陷，见限制） |
| 解码 CLI（`decode_cli.py`） | `--hex` / `--file` | 文本 / JSON（默认脱敏） | 可用 |
| Web 解码界面（Flask，`web/app.py`） | 粘贴报文 | 页面结果 + `POST /api/decode` JSON | 可用 |
| 报文语料回归 | 福建 23 条 / 北京 25 条真实报文 | CRC + 要素级基线断言 | 可用 |

**不是什么**：

- 不是生产级水文数据平台/网关：不负责入库、调度、告警与设备管理，应看下游业务系统。
- 不负责真实硬件/生产 broker 联调：本仓只在本地/测试环境验证编解码正确性。
- 不提供 SL427 下行命令的完整回显（当前只输出「下行报文」摘要），详见 `CONTRACTS.md` 已知限制。

## 快速开始

**前置条件**：Python 3.10+（本机验证环境 3.14.2；CI 矩阵 3.10/3.11/3.12）；`PyYAML>=6.0`（仅 YAML 多站模式需要）；`flask`（仅 Web 界面需要）；MQTT 模拟需系统安装 `mqttx` CLI（可选）。

```bash
# 1. 获取代码
git clone https://github.com/wainshine/SL651.git && cd SL651

# 2. 安装依赖
cd sl651-toolkit && pip install -r requirements.txt && cd ..

# 3. 一键门禁（与 CI 同一条命令）
bash scripts/check.sh
```

**预期输出**（真实输出，节选）：

```text
[OK] 主测试套件 (test_sl651.py): 通过
...
[OK] 规约符合性 (test_spec_conformance.py): 通过

结果: 12/12 个套件全部通过
```

解码一条报文（在 `sl651-toolkit/` 下执行）：

```bash
cd sl651-toolkit
python3 tools/decode_cli.py sl651 --hex "7E7E1000123456781234320025020003140612020000F1F1001234567848F0F014061202002019000055071900021538121290033D9E"
```

**常见失败**：

| 现象 | 原因 | 解决 |
|---|---|---|
| `ModuleNotFoundError: No module named 'yaml'` | 依赖未安装 | `cd sl651-toolkit && pip install -r requirements.txt` |
| `can't open file '.../tests/run_all.py'` | 在错误目录直接跑测试 | 在仓根用 `bash scripts/check.sh`（脚本会自动进 `sl651-toolkit/`） |
| `ModuleNotFoundError: No module named 'flask'` | Web 可选依赖未装 | `pip install -r requirements.txt`，再 `python3 web/app.py` |

## 架构与目录

```text
SL651/
├── sl651-toolkit/          # Python 工具包主体（协议核心/模拟器/CLI/Web/测试/文档）
├── .github/                # GitHub Actions CI（.github/workflows/ci.yml）
├── docs/                   # 文档地图（docs/README.md）
├── scripts/                # 本地门禁（scripts/check.sh）
├── VERSION                 # 版本唯一源
├── AGENTS.md               # Agent 工作准则
├── HANDOVER.md             # 交接文档（当前状态/待办/坑）
├── CHANGELOG.md            # 变更日志
├── CONTRACTS.md            # 对外契约（API/CLI/Web 不变量）
├── README.md               # 本文件
├── LICENSE                 # Apache-2.0
└── .gitignore              # 忽略规则（凭据/缓存/本地规约 PDF）
```

| 组件 | 路径 | 职责 | 谁可改 |
|---|---|---|---|
| SL651 协议核心 | `sl651-toolkit/sl651/` | SL651 帧编解码、要素表、CRC16、ASCII、多包重组 | 编码会话 |
| SL427 协议核心 | `sl651-toolkit/sl427/` | SL427 帧编解码、AFN 分派、CRC8、DIV 重组 | 编码会话 |
| 设备模拟器 | `sl651-toolkit/simulator/` | 水位/雨量/墒情站生成器、MQTT/TCP 发送、定时引擎 | 编码会话 |
| CLI | `sl651-toolkit/tools/` | `decode_cli.py` 解码、`simulate_cli.py` 模拟 | 编码会话 |
| Web | `sl651-toolkit/web/app.py` | Flask 单文件解码界面 + `/api/decode` | 编码会话 |
| 测试 | `sl651-toolkit/tests/` | 12 套件 + `run_all.py` 统一入口 | 编码会话 |
| 语料 | `sl651-toolkit/examples/` | 福建/北京/基础示例报文、多站 YAML | 主会话 |
| 规格文档 | `sl651-toolkit/docs/` | `project.md`（规格 SSOT）、修复报告、历史交接快照 | 主会话 |
| 审计留痕 | `sl651-toolkit/audit/` | 历史审计/自审计报告（只追加） | 审计会话 |

**数据流**：`examples/ 报文或设备现场抓包 → decode_cli / web/app.py → sl651|sl427 解码器 → DecodedMessage → 文本/JSON`；模拟方向：`站点生成器 → 编码器 → MQTT/TCP → 中心站/抓包工具`。

**单一事实源指针**：协议规格与功能码以 `sl651-toolkit/docs/project.md` 为准；对外契约与不变量以 [CONTRACTS.md](./CONTRACTS.md) 为准；本 README 只做导航，不重复正文。

## 文档地图

| 想了解 | 看这里 | 维护者 |
|---|---|---|
| Agent 必读纪律与自主推进规则 | [AGENTS.md](./AGENTS.md) | 主会话 |
| 现在做到哪、下一步、有哪些坑 | [HANDOVER.md](./HANDOVER.md) | 主会话 |
| 改了什么、哪个版本 | [CHANGELOG.md](./CHANGELOG.md) | 主会话 |
| 对外输入/输出/不变量/失败模式 | [CONTRACTS.md](./CONTRACTS.md) | 主会话 |
| 协议规格（帧结构/功能码/要素/测试清单） | [sl651-toolkit/docs/project.md](./sl651-toolkit/docs/project.md) | 主会话 |
| 工具包详细用法（CLI/API/模拟器/版本历史） | [sl651-toolkit/README.md](./sl651-toolkit/README.md) | 主会话 |
| 模块级说明 | `sl651-toolkit/{sl651,sl427,simulator,tools,web}/README.md` | 模块开发者 |
| 全部文档索引与位置约定 | [docs/README.md](./docs/README.md) | 主会话 |
| 历史审计/修复记录 | `sl651-toolkit/audit/`、`sl651-toolkit/docs/fix_report_*.md` | 历史会话 |
| 版本号 | [VERSION](./VERSION) | 主会话 |

## 测试与验证

| 目的 | 命令 | 通过标准 | 耗时 |
|---|---|---|---|
| 本地门禁（**改完必跑**，= CI 命令） | `bash scripts/check.sh` | 退出码 0，末行 `12/12 个套件全部通过` | 1~2 分钟 |
| 单独主套件 | `cd sl651-toolkit && python3 tests/test_sl651.py` | 61 项全过 | 约 30 秒 |
| pytest 全量（可选） | `cd sl651-toolkit && python3 -m pytest -q tests` | 206 passed | 约 6 秒 |
| 真实语料解码 | `cd sl651-toolkit && python3 tools/decode_cli.py sl651 --file examples/fujian_messages.txt` | 23 条 CRC 通过、无异常 | 约 5 秒 |
| Web 界面 | `cd sl651-toolkit && python3 web/app.py` | 浏览器打开 `http://127.0.0.1:5050` 可解码 | — |

```bash
# 一键跑本仓最常用的验证（CI 用的同一条命令）
bash scripts/check.sh
```

**手动验收清单**：

- [ ] 用一条福建报文解码：地址默认脱敏、CRC 通过、要素数值与基线一致。
- [ ] 编码一条定时报再解码：地址/时间/要素值往返一致。
- [ ] Web 界面粘贴非法 hex：返回 400 错误提示而不是 500 崩溃。
- [ ] 模拟器 TCP 模式能对本地监听端口发出可解码的帧。

## 已知限制

| 限制 | 影响 | 规避方式/计划 |
|---|---|---|
| **Gen3 自审计剩余未修项**：旧双 `01 01` 方言正文（F-02）、`f_len==0`/40H A 开头 HEX（F-03/F-05 家族）、加报单点/发送器统计（F-31/F-32/F-34/F-35）、YAML schema（F-36）、Web 输入上限（F-40）、CLI/Web 多包（F-41）、架构项 A-1/A-3/T-04 | 已知缺陷仍在；**阻断发版/交付** | 逐条见 [HANDOVER.md](./HANDOVER.md) `known_gaps`；v1.6.0/v1.7.0 已修复 19 项（见 [fix_report_v1.6.0](./sl651-toolkit/docs/fix_report_v1.6.0.md)、[fix_report_v1.7.0](./sl651-toolkit/docs/fix_report_v1.7.0.md)） |
| 分帧重组歧义检测基于到达间隔/跨度阈值（默认 2s/30s）；协议无报文标识，阈值内跨报文交错仍无法 100% 判定 | 极端丢包/重放场景可能混组 | v3.2 F-13 已加歧义标记 + `strict_reassembly`；残余属协议层限制 |
| `decode()` 对尾随字节宽容且 `frame_length` 记输入总长 | 无法区分帧长与输入长度 | v3.2 A-3/F-09；历史兼容策略 |
| CLI/Web 不支持 `feed()` 多包重组（仅库 API 支持） | 真实抓包多包帧需写脚本处理 | v3.2 F-41；排期 |
| 模拟器仅支持 SL651 帧流（无 SL427 适配器）；加报/发送器统计仍不完善 | 不能模拟 SL427 设备，失败可观测性不足 | [CONTRACTS](./CONTRACTS.md) §8；排期 |
| 规约 PDF 目录（本地可选目录 `行业规范/`，不入库） | fresh clone 无 PDF，无法查阅原文 | 属于预期：PDF 体积大且不入库；需要时向业主索取或从标准渠道获取 |
| 历史提交中含 1 个手机号形态字符串（已推送） | 隐私合规风险（P0-D7-01 残余） | 工作区已占位化；历史清理需业主批准后做 `git filter-repo`，未执行 |
| `LICENSE` 版权行仍为 Apache 模板占位（未写版权人/年份） | 再分发归属不清 | v3.2 D-4；补版权行需业主确认署名，未修改 |
| 本机 Python 3.14.2 vs CI 3.10~3.12 | 本机通过不代表 CI 通过（反向亦然） | 以 CI 矩阵为准；CI 加 3.13/3.14 与 lint/type/coverage 已排期（v3.2 T-03） |

> 只写**当前真实存在**的限制，修掉后删除。未来功能见 `sl651-toolkit/docs/project.md` 的 Roadmap。

## 许可与致谢

- **许可**：[Apache-2.0](./LICENSE)。
- **第三方依赖**：`PyYAML`（配置文件，MIT）、`flask`（Web 界面，BSD-3-Clause）；模拟器 MQTT 模式调用系统 `mqttx` CLI（非 Python 依赖）。
- **规约文本**：SL651-2014 / SL/T 427-2021 / 福建省水文监测数据接入规定等 PDF 仅作本地参考、不入库，版权归标准发布机构。
- **致谢**：本项目在 SL651/SL427 协议解析思路上部分参考了南京蓉水自动化技术研究所的在线报文解析工具（http://njnrs.com），仅参考思路与验证样本，未复制其代码。
