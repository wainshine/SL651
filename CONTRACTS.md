# SL651 水文规约工具包 对外契约（CONTRACTS）

> 文档ID：`SL651-API-001`｜状态：生效｜归属：主会话｜生效：`2026-12-01`
> 关联：[sl651-toolkit/docs/project.md](./sl651-toolkit/docs/project.md)（协议规格唯一事实源）、[README](./README.md)、[HANDOVER](./HANDOVER.md)、[AGENTS](./AGENTS.md)
> 一句话：本文件是**本仓对外承诺的合同**；代码与本文冲突时先停下对齐，不得单方面按代码执行。

## 1. 读谁（本仓的输入）

| 上游 | 提供方 | 入口（路径/接口） | 格式与版本 | 频率/时机 | 失败怎么办 |
|---|---|---|---|---|---|
| 规约文本（SL651-2014、SL/T 427-2021） | 行业规范 PDF | `行业规范/`（本地只读目录，不入库） | PDF / 预转 TXT | 按需查阅 | 缺失时不阻塞实现；以代码常量与历史审计结论为准 |
| 真实/示例报文语料 | 福建/北京等验证语料 | `sl651-toolkit/examples/{fujian,beijing,sample}_messages.txt` | 每行一条 HEX，`#` 开头为注释 | 测试/冒烟时 | 逐行解码，失败计入 errors 并以非零退出（CLI） |
| 多站点模拟配置 | 使用者 | `sl651-toolkit/examples/stations.yaml`（`simulate_cli --config`） | YAML（PyYAML>=6.0） | 模拟器启动时 | 校验失败拒绝启动并报错（不静默用默认值） |
| MQTT broker / TCP 接收端 | 使用者环境 | `--broker host:port` / `--target host:port` | MQTT 3.1.1（mqttx CLI）/ 原始 TCP | 模拟器运行时 | 发送失败返回 False（当前 mqttx 成功语义有缺陷，见第 8 节） |

**只读声明**：上表路径只读；如需上游变更（规约更新、语料补充）→ 由主会话发工单/登记，不得自行改外部仓。

**输入校验**：HEX 去空白后须偶数长度、以 `7E7E`（HEX/BCD）或 `01`（ASCII，兼容旧双 `01 01`）开头；不符合抛 `DecodeError`（解码器）或 CLI 返回非零。YAML 校验端口/地址/间隔/站点类型，失败抛 `ValueError`/拒绝启动。

## 2. 谁读我（本仓的输出）

| 消费方 | 消费内容 | 入口（路径/接口） | 格式与版本 | 兼容承诺 | 通知方式 |
|---|---|---|---|---|---|
| Python 下游（网关/测试脚本） | 编解码 API | `import sl651`、`import sl427` | Python 3.10+；`SL651Decoder`/`SL651Encoder`/`SL427Decoder`/`SL427Encoder`、`DecodedMessage`/`ElementValue`、`to_dict()`、`ProtocolError/EncodeError/DecodeError` | 见第 5 节 | CHANGELOG |
| 运维/测试人员 | 解码 CLI | `python3 tools/decode_cli.py {sl651\|sl427} --hex/--file [-o json]` | 文本 / JSON | 见第 5 节 | CHANGELOG |
| 联调/演示人员 | 设备模拟器 | `python3 tools/simulate_cli.py ...`（MQTT/TCP） | 真实 SL651 帧流（SL427 适配器未实现，见第 8 节） | 见第 5 节 | CHANGELOG |
| 浏览器用户 | Web 解码界面 | `python3 web/app.py` → `GET /`、`POST /api/decode` | HTML + JSON | 见第 5 节 | CHANGELOG |

**产物清单**（可被下游消费的稳定产物）：

| 产物 | 路径 | 生成方式 | 是否可重建 | 是否入 git |
|---|---|---|---|---|
| SL651 编解码包 | `sl651-toolkit/sl651/` | 源码 | 是 | 是 |
| SL427 编解码包 | `sl651-toolkit/sl427/` | 源码 | 是 | 是 |
| 解码 CLI | `sl651-toolkit/tools/decode_cli.py` | 源码 | 是 | 是 |
| 模拟器 CLI | `sl651-toolkit/tools/simulate_cli.py` | 源码 | 是 | 是 |
| Web 解码界面 | `sl651-toolkit/web/app.py` | 源码 | 是 | 是 |
| 示例报文语料 | `sl651-toolkit/examples/*.txt` | 已收录 | 否（外部输入） | 是 |

## 3. 不变量

> 不变量 = 无论内部怎么改，对外永远成立的条件；每条都能被测试或门禁验证。

| ID | 不变量 | 违反后果 | 验证方式 |
|---|---|---|---|
| INV-1 | SL651 帧：起始 `7E 7E`（HEX/BCD）或单 `01`（ASCII，兼容旧双 `01 01`），结束符按功能码（ETX/ENQ），CRC16 覆盖起始符至结束符、2 字节大端 | 与现场设备/平台无法互通 | `tests/test_sl651.py::test_decode_njnrs`、`test_encode_decode_roundtrip` |
| INV-2 | CRC 算法固定：SL651 用 CRC-16/MODBUS（多项式 0xA001、初值 0xFFFF），验证向量 `crc16(b"123456789") == 0x4B37` | 全部帧 CRC 失败 | `tests/test_sl651.py::test_crc` |
| INV-3 | SL427 帧 `68H … 16H`，校验字节为 CRC8（多项式 0xE5、初值 0x00），与 njnrs 示例 CRC 双向印证 | SL427 帧被拒/误收 | `tests/test_sl651.py::test_crc8`、`test_sl427_decode` |
| INV-4 | BCD 编码：数值大端；SL651 负数首字节 `0xFF`；奇数位地址按规约 6.6.3.3b 用 `A` 补齐（仅显式 `a_pad_guides` 路径） | 数值/地址错值 | `test_negative_bcd`、`test_protocol_contracts.py::test_a_pad_bcd` |
| INV-5 | 要素表：表 C.1 HEX 132 键、ASCII 130 字面键、表 G.1 独立；新增要素只增不改名 | 要素名/单位/量程错 | `tests/test_constants_spec.py` |
| INV-6 | 45H 状态位低 12 位有效（表58），兼容 2B/4B 数据宽度；4B 保留位非零写 `warnings` | 误读状态/告警 | `tests/test_sl651.py::test_sl651_status_fill`、`test_protocol_contracts.py::test_45h_reserved_bits` |
| INV-7 | 异常契约：编码非法输入统一抛 `EncodeError`；解码畸形帧统一抛 `DecodeError`；SL651/SL427 共享同一组异常类 | 调用方 `except` 失效 | `tests/test_protocol_contracts.py::test_exception_identity`、`test_encoder_invalid_inputs` |
| INV-8 | 默认脱敏：CLI/Web 默认遮蔽中心站/遥测站地址与密码，并对 `elements` 中密码类（旧/新密码、设置响应）与地址/信道类（站点地址、转发站地址、主备信道）载荷脱敏；原始报文默认不完整回显（`--show-raw` 才显示）。统一实现：`sl651/redact.py` | 隐私泄漏 | `tests/test_sl651.py::test_cli_json_masking`、`test_web_api`；`tests/test_protocol_contracts.py::test_redact_shared_module` |
| INV-9 | 提交门槛：`bash scripts/check.sh` exit 0（12 套件全绿）；CI 同一条命令 | 回归流入主干 | `.github/workflows/ci.yml`、`scripts/check.sh` |
| INV-10 | SL427 分帧重组消息：`reassembled=True`、`crc_scope="fragment"`，`crc_ok` 仅表示各分片逐片 CRC 通过（非整帧 CRC）；重组歧义（分片到达间隔/组内跨度超阈值）时 `reassembly_ambiguous=True` 且 `crc_ok=False`；`data_len` 为重组数据长度；严格模式下歧义组直接丢弃并记 `errors` | 下游把逐片 CRC 当整帧 CRC / 把歧义数据入库 | `tests/test_sl427_multiframe.py::test_reassembly_ambiguity_marked`、`test_strict_reassembly_drops_ambiguous` |

## 4. 格式版本

| 项 | 值 | 说明 |
|---|---|---|
| 文件编码 | UTF-8 | 读写双方统一；禁止 GBK 混用 |
| 时区 | Asia/Shanghai | 报文时间字段按规约 BCD 本地时间，展示按本地时区 |
| 单位 | m / mm / m³/s / V / ℃ | 要素单位随要素表（表 C.1）定义，禁止裸数 |
| 坐标系 | 无 | 本仓不处理空间数据（无坐标字段） |

| 对象 | 格式版本 | 版本字段位置 | 当前版本 | 升级规则 |
|---|---|---|---|---|
| `DecodedMessage.to_dict()` JSON | 无显式 schema 字段 | 键集合由协议决定（SL651/SL427 不同，见第 8 节） | 随代码 | 新增键 = 兼容；删/改名/改语义 = 不兼容 |
| CLI `-o json` 输出 | 无显式版本字段 | 顶层 `results`/`errors` 结构 | 随代码 | 同上；本次 W1 未改行为 |
| Web `POST /api/decode` 响应 | 无显式版本字段 | `{info, elements, crc_ok}` 或 `{error}` | 随代码 | 同上 |

**版本规则**：协议规约版本固定为 SL651-2014、SL/T 427-2021（无 edition 字段，见第 8 节）；工具包产品版本唯一源为仓根 `VERSION`；格式不兼容变更必须升主版本 + 更新本文件 + CHANGELOG。

## 5. 兼容承诺

- **向后兼容**：新增要素/字段/CLI 选项、放宽输入校验 → 允许，在 CHANGELOG 标“兼容”。
- **不兼容**：删除/改名/改语义/收紧校验 → 必须：升格式主版本 + 更新本契约 + CHANGELOG 登记 + 通知下游消费方。
- **弃用流程**：标记弃用 → 至少保留一个次版本 → 再删除；弃用期内在本文件与 CHANGELOG 双处登记。
- **禁止**：静默改行为、静默改字段语义、消费方未签收就合并不兼容变更（治理红线 GOV-L0-7）。
- **版本指针**：本仓版本唯一源为仓根 `VERSION`；对外契约版本以本节第 4 节的表格为准，两者不一致时以第 4 节为准。

## 6. 失败模式

| 失败场景 | 检测方式 | 对外表现 | 降级/补偿 | 负责方 |
|---|---|---|---|---|
| 报文非 HEX/长度非法/起始符错误 | 解码器入口校验 | 抛 `DecodeError`；CLI 非零退出并打印错误 | 无（拒绝解析，不猜） | 本仓 |
| CRC 校验不通过 | `crc_ok=False` | API 返回消息但标记 `crc_ok=False`；`feed()` 计入 `errors`/`dropped_frames`（SL427） | 调用方决定是否入库 | 本仓 |
| 未知要素引导符/功能码/AFN | 解析分派 | 降级原始字节摘要 + `warnings`（不拒整帧） | 保留原始数据供人工核 | 本仓 |
| 数据域短于规范 | 长度校验 | 合法填充（`0xAA`/`0xFF`）降级 `-` + warning；非法截断按既有契约降级（部分分支仍静默，见第 8 节） | 部分完成（v3.2 F-17/F-18 待修） | 本仓（待修） |
| 多包 SYN/ETB 未凑齐 | `feed()` 缓冲 | 不产出消息，保留 pending；超时/上限进 `errors` | 继续接收后续分片 | 本仓 |
| Web 非法输入 | `POST /api/decode` 校验 | HTTP 400 + `{error}` JSON | 无 | 本仓 |
| 依赖缺失（PyYAML/flask） | import/启动 | 明确报错退出非零 | 按 README 安装依赖 | 使用者 |
| 发送失败（模拟器） | Sender 返回值 | `send()` 返回 False；引擎日志/统计现状不足（v3.2 F-25/F-28/F-35） | 修复前不可信 | 本仓（待修） |

**错误约定**：CLI 退出码 `0`=成功；`1`=参数/IO 错误；`2`=存在解码失败条目（历史行为，见 v3.2 F-39）。Web 成功 `200`、非法输入 `400`。异常类统一为 `sl651.errors` 中的 `ProtocolError`/`EncodeError`/`DecodeError`（SL427 复用同一组）。

## 7. 样例

**输入样例**（福建规定 23 条中的 0x32 定时报，最小可运行）：

```text
7E7E1000123456781234320025020003140612020000F1F1001234567848F0F014061202002019000055071900021538121290033D9E
```

**输出样例**（`python3 tools/decode_cli.py sl651 --hex ...`，地址已默认脱敏）：

```text
功能码        : 0x32 (定时报)
方向          : 上行（遥测站→中心站）
CRC 校验      : 通过 (接收=0x3D9E, 计算=0x3D9E)
要素数据 (3 项): 20 当前降水量 5.5mm / 07 当前蒸发 21.5mm / 38 电池电压 12.90V
```

**最小消费示例**：

```python
from sl651 import SL651Decoder
r = SL651Decoder().decode_hex("7E7E1000123456781234320025020003140612020000F1F1001234567848F0F014061202002019000055071900021538121290033D9E")
assert r.crc_ok and len(r.elements) == 3
print(r.to_dict()["elements"])
```

> 样例必须与实际产物一致；样例过期即契约缺陷（由 `check_drift.py` 与审计发现）。修改样例 = 修改契约，须走第 5 节流程。

## 8. 已知限制（截至 2026-12-02 / v1.7.0；与 Gen3 v3.2 + 三代报告复核结论一致）

> 来源：`sl651-toolkit/audit/audit_report_v3.2.md`（Gen3 自审计）+ `sl651-toolkit/audit/audit_review_v3.3.md`（三代报告复核）。v1.6.0/v1.7.0 已修复其中 19 项（见 §9），以下为**仍未闭环**项，不得对外宣称已支持。

| 限制 | 影响 | 依据 |
|---|---|---|
| SL427 下行帧结构化回显覆盖参数设置（10H~31H）、控制（90H~96H）、配置（A0H~A2H）、查询（50H~65H）与链路检测（02H）；40H~4FH 等规约未在本工具实现解析的 AFN 仍按原始字节 + warning 展示 | 少数非标准/未实现下行命令仍无法字段级审计 | v3.2 F-23 已闭环主体，剩余为能力边界 |
| SL427 分帧重组歧义检测基于分片到达间隔/组内跨度阈值（默认 2s/30s）；协议无报文标识，阈值内的跨报文交错仍无法 100% 判定 | 极端丢包/重放场景仍可能混组 | v3.2 F-13 已加歧义标记与严格模式，残余为协议层限制（可用 `strict_reassembly=True`） |
| SL651 `decode()` 对尾随字节宽容，`frame_length` 记为输入总长（历史兼容策略） | 无法区分“帧长”与“输入长度” | v3.2 A-3/F-09（未修） |
| `to_dict()` 键集合两协议不同、`direction` 类型一方为 int 一方为 str；无 `spec_edition`/`schema_version` 字段 | 跨协议消费需适配层 | v3.2 A-1/A-9（架构项，未修） |
| CLI/Web 不调用 `feed()`，SYN/DIV 多包无法在界面/批量模式重组（仅库 API 支持） | 真实抓包多包帧需写脚本处理 | v3.2 F-41（未修） |
| 模拟器仅支持 SL651 帧流（`SimulatorEngine` 硬编码 `SL651Encoder`），无 SL427 适配器 | 不能模拟 SL427 设备 | 三代报告 A-07（契约已按实际收窄，能力未实现） |
| 模拟器加报单点/水位加报双重边沿、发送器无失败计数/退避、YAML schema/编码（F-31/F-32/F-34/F-35/F-36） | 联调告警与失败可观测性不足 | v3.2（未修，排期） |
| Web 无 `MAX_CONTENT_LENGTH`/输入上限、异常外发原始信息（F-40/S-6） | 大报文可致内存/CPU 压力 | v3.2（未修，排期） |
| 旧双 `01 01` 方言正文被当 ASCII 解析（elements 为空） | 现场旧厂商帧“成功解码”为空要素 | v3.2 F-02（未修；测试已锁定现状并注明） |
| 均匀报仅支持“单一重复要素”结构；多要素重复组与 40H/42H A 开头 HEX 参数、`f_len==0` 静默截断仍待处理 | 特定非标帧解析不完整 | v3.2 F-03/F-05 家族（未修） |
| 包内 `sl651.__version__` 与仓根 `VERSION` 手工同步（v1.6.0 已同批改为 1.6.0）；Web 界面展示取包内版本 | 版本升位需同批改两处 | A-9（流程约束） |

## 9. 变更记录

| 版本 | 日期 | 变更 | 类型 | 工单/规则 | 消费方签收 |
|---|---|---|---|---|---|
| 初版 | `2026-12-01` | 首版契约（W1 规范化整改建包） | 兼容（新增） | W1 接入批次 / P2-D6-01 | 待签收 |
| 1.6.0 | `2026-12-02` | 契约收窄与补齐：INV-8 增加 elements 脱敏（实现 `sl651/redact.py`）；模拟器输出澄清为仅 SL651 帧流；已知限制按已修/未修重排；编码器校验增强（站址/水质 bit/interval） | 兼容（新增脱敏与更严格校验；合法输入行为不变） | 三代报告复核 / audit_review_v3.3 | 待签收 |
| 1.7.0 | `2026-12-02` | 重组歧义与 CRC 语义（INV-10、`reassembly_ambiguous`/`crc_scope`、strict 模式）；SL427 下行帧结构化回显（F-23）；CLI/Web 重组展示 | 兼容（新增字段/能力；歧义组 `crc_ok` 由 True 改 False 属安全修正） | v3.2 F-13/F-21/F-23 | 待签收 |
