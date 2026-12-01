# SL651-Toolkit 代码审计报告 v3.2

> 审计角色：代码审计 3 代（只发现问题、提出改进方案，不修改源码）
> 审计日期：2026-12-01
> 基线版本：v1.5.1（git `ef6ec39`，`git describe --tags` = `v1.5.1`，工作区干净）
> 审计方式：全量代码/文档阅读 + 4 个并行子审计（跨模块、SL427、Web/测试、模拟器/CLI）+ 运行时回放 + 变异/性能探针
> 基线验证：`python3 tests/run_all.py` → **12/12 通过**；`python3 -m pytest -q tests` → **185 passed**；福建 23 条 / 北京 25 条示例解码通过
> 与历史报告的关系：v1.1~v3.1 已闭环的规约条文/字节序问题不重复；本文优先**架构级缺陷、跨模块缺陷、运行时缺陷、测试假绿与文档真实性**。历史已记录但仍未收敛的事项会标注「沿用/残余」，不冒充新发现。

---

## 一、结论总览

**一句话结论**：协议语义层的打磨已经相当成熟（CRC、定义符、真实语料、异常契约、分帧缓存等都经过多轮验证），但工程形态仍是「两个巨型解码脚本 + 一个演示型模拟器 + 12 个手工测试脚本」，不是可复用、可安装、可观测的协议内核；最危险的问题不在规约细节，而在**运行期静默失真**（mqttx 假成功、均匀报丢组、SL427 FFxx/54H/填充误判、引擎停不下来）和**测试假绿**（数值断言缺失、测试固化错误口径）。

### 1.1 优先级汇总

| 级别 | 数量 | 代表问题 |
|------|------|----------|
| **P0 / Critical** | 1 | `mqttx` 连接失败仍返回 rc=0，模拟器持续打印「已发送」，全量静默丢数 |
| **P0 / High** | 7 | 0x31 均匀报从第 2 组起数据损坏；SL427 FFxx 子功能错位；54H 位图错表；0xAA/0xFF 填充误吞合法 BIN；DIV 混组产出 `crc_ok=True` 错误数据；引擎 `start()` 不可停；49H/96H 密码要素经 Web/CLI/JSON 明文输出 |
| **P1 / High** | 8 | SL427 下行解码 0 覆盖但能力矩阵标 ✅；模拟器雨量按「调用次数」而非分钟累计（默认 5 倍偏小）；水位加报双重边沿；发送器致命错误导致站点永久死亡；测试断言缺失（充值量/符号水位/旧方言/54H 均可被破坏而通过）；无打包/无覆盖率/CI 无超时 |
| **P2 / Medium** | 约 20 | SL427 短数据域静默空结果、时间校验不一致、DIV 重组 `_format_addr` 裸 `ValueError`、`feed()` 在 `68 L` 分片边界丢半帧、Web 大输入放大、CLI/Web 不支持 `feed()` 多包、编码器容器形状泄漏 `ValueError` 等 |
| **P3 / Low** | 约 12 | 根 README 仍写 10 套件、`build_query_body` 文档与返回值不符、`--proto` 命名、退出码语义、LICENSE 占位符、无 NOTICE、无架构文档等 |

> 说明：数量为报告条目计数，不是「独立缺陷数」；同一根因（如缺少共享模型/缺少注册表）在多个模块的投影分别计数，便于排期。

### 1.2 审计边界

- **覆盖**：`sl651/`、`sl427/`、`simulator/`、`tools/`、`web/`、`tests/`、`docs/`、两份 README、`.github/workflows/ci.yml`、`requirements.txt`、`examples/`、`LICENSE`。
- **不覆盖**：规约 PDF 与代码的逐条条文比对（历史 v3.0/v3.1 已完成）、真实硬件互通、生产 broker/网关联调、性能压测的规模化结论。
- **验证原则**：所有 High/Critical 均有运行时复现；仅静态阅读可确认的项明确标注「代码审阅」；子审计结果经抽样复核，未直接照单全收。

---

## 二、架构级缺陷

### A-1（根因）共享协议内核缺失：`sl427` 单向依赖 `sl651`，两套结果模型不可互换

**证据**

- `sl427/decoder.py:13-21`、`sl427/encoder.py:11-13`、`sl427/constants.py:20`、`sl427/__init__.py:15` 共 9 处 `from sl651...`；`import sl427` 会连带加载 `sl651.decoder`/`sl651.encoder`（实测 `sys.modules` 含 7 个 `sl651.*`）。
- `sl651/bcd.py:32` 的 `bcd_bytes_to_int_le` docstring 直接写「用于 SL427 数据域」；`sl651/__init__.py:27` 导出 SL427 专用 `crc8`。通用原语被放进「水文协议」包，形成分层倒置。
- 两个 `DecodedMessage` 分别 **30 / 18 个字段，仅 9 个同名**；`direction` 一边 `int` 一边 `str`；CRC 字段 `crc_received/calculated` vs `crc_recv/calc`；`ElementValue` 仅 6/9 同名，`value` 一边 `Any`、一边声明 `str`（实际混入 `float/int`）。
- `to_dict()` 键集合不同；Web `frame_info` 只能靠「键是否存在」做协议适配（`web/app.py:440-490`）。

**影响**

- 不能只安装/裁剪 `sl427`；第三方要写两套适配层；新增第三个协议会复制第三套模型。
- 「同名不同义」导致跨协议入库、告警、UI 无法共用；历史审计反复出现的「同一语义多处实现」正是该根因的直接产物。

**改进方案**

1. 新建中性 `common/`（或 `protocol_common/`）：`bcd`、`crc`、`errors`、`address`、`model`、`registry`、`redact`、`time`。
2. 定义统一 `ElementValue(code, name, value: int|float|Decimal|str|None, unit, data_type, byte_len, decimal, signed, raw, display)` 与 `DecodeResult(header, payload, elements, crc, issues, reassembled, packet_count)`；协议头作为子类型（`Sl651Header`/`Sl427Header`）。
3. 定义 `ProtocolCodec` 接口（`decode_frame`、`encode_*`、`stream()`），`sl651`/`sl427` 只依赖 `common`；旧导入路径保留一版 shim。
4. 增加边界测试：`import sl427` 不得加载 `sl651.decoder/encoder`；两协议 `to_dict()` 必须通过同一 schema 校验。

---

### A-2 巨型 Decoder + 展示逻辑下沉 + 三份格式化

**证据**

- `SL651Decoder` 类体从 286 到 1616 行，约 **1331 行 / 25 个方法**；`SL427Decoder` 类体 1121~1846 行，约 **726 行**。
- 单函数规模（AST 统计）：`_parse_elements` **211 行 / 36 个控制分支**；`_decode_binary` 166 行；`_decode_new_ascii` 153 行；`_parse_downlink_body` 122 行 / 19 分支；`_parse_data_field_impl` **292 行 / 50 分支**；`_parse_query_response` **200 行 / 49 分支**；`_parse_control_response` 96 行 / 23 分支。
- 展示逻辑在「协议核心」里：`_build_byte_map`（195-217）、含中文字段名的 `_build_byte_table`（220-276）、`direction_label`（915）、`display_value`（33-37）、`to_dict` 把数值/CRC 预格式化为字符串（74-99）。
- 同一展示逻辑至少三份：核心 byte_table、CLI `format_sl651/427`（71-154）、Web `frame_info` + 403 行内嵌 HTML/JS（26-428、440-490）。

**影响**

- 任何展示调整都要改协议核心；核心 API 泄漏中文 UI 语义；`to_dict()` 不适合机读。
- 新增一个 AFN/要素要在一个 200~300 行的 if/elif 链中改多处；无法独立测试「取帧/校验」「语义解析」「展示」。
- 现有测试只能通过私有函数（`_parse_comprehensive`、`_parse_signed_bcd` 等）覆盖内部步骤，进一步固化耦合。

**改进方案**

- 拆 `framing.py`（取帧、重同步、CRC、长度策略）、`parse.py`（语义解析，按注册表分派）、`model.py`（数据模型）、`view.py`（十六进制视图/字节表/中文标签）；`to_dict()` 只输出原始类型，另设 `to_view()` 或 `formatters/`。
- 用 `FieldLayout`/`ElementDef` 数据驱动替代巨型 if/elif；每个 handler 独立可测。
- CLI/Web 共用 `presentation` 层，禁止在核心写中文列名和 UI 字段。

---

### A-3 有状态 Decoder 的双入口：CRC、尾随字节、并发与复杂度都不一致

**证据**

- 两个 Decoder 都持有 `_buf/_pending/_pending_meta/errors/dropped_frames`（`sl651/decoder.py:289-306`、`sl427/decoder.py:1128-1140`），**无锁**；`SL651Encoder._serial` 同样可变且无锁（`sl651/encoder.py:123,166-169`）。
- **CRC 策略不一致**：同一坏 CRC 单帧，`SL651Decoder.feed()` 返回 1 条 `crc_ok=False` 的消息；`SL427Decoder.feed()` 返回 0 条并写 `errors`。`decode()` 两边都返回 `crc_ok=False`。
- **尾随字节不一致**：SL651 `decode()` 只校验到 `etx_pos`，合法帧后加 4B `DEADBEEF` 仍 `crc_ok=True`，`frame_length` 记为输入总长（46→50）；SL427 严格按 `L` 拒绝。v2.1 曾明确「宽容解析」是设计选择，但公共 API 未声明，且 `frame_length` 语义已失真。
- **性能**：`feed()` 每提取一帧执行 `self._buf = self._buf[consumed:]`（`sl651/decoder.py:336`、`sl427/decoder.py:1165`），bytes 不可变导致 O(N²) 复制。实测 SL651：50k 帧 2.2MB **8.21s**、100k 帧 4.4MB **29.16s**；SL427：100k 帧 1.27MB **5.97s**。
- **尾随输入放大**：`SL651Decoder.decode()` 对 1MB 合法前缀 + 尾随数据耗时 **0.437s**，`byte_map` 字符串 **5.0MB**；Web 对 16MB 合法前缀实测 **4.66s / RSS 243.6MB**。原因是 `_build_byte_map` 遍历整个输入，且无输入上限。
- **多包混组**：SL651 key 为 `(is_ascii, center, station, pwd, func, direction)`、SL427 key 为 `(dir, addr, afn, func_code)`，协议无报文 ID；SL427 仅「同一 DIVS 内容不同」才清组，旧组高分片 + 新报文末片可拼成 `reassembled=True, crc_ok=True` 的错误数据（详见 F-14）。

**影响**

- 同一帧从 `decode()` 或 `feed()` 进入结果不同；网关若信任 `feed()` 会把坏 CRC 数据入库。
- 多线程共享 Decoder 会交叉污染缓冲/重组状态；库文档没有「线程封闭」或锁的契约。
- 长驻接收端在批量/突发输入下会出现可观测的超线性退化和内存放大；Web 暴露到共享网络时是可利用的 DoS 面。

**改进方案**

1. 拆无状态 `FrameCodec.decode_frame(frame, strict=True)` 与显式 `StreamSession`（持有缓冲/重组状态、明确锁或线程封闭）。
2. 统一 `CrcPolicy = REJECT | MARK` 与 `TrailingPolicy = STRICT | TOLERANT`，在构造器/入口显式选择；`decode()` 默认严格，`feed()` 提供 `FeedResult(messages, issues, pending_bytes, dropped)`。
3. 缓冲改为 `bytearray + offset` + 周期性压缩；增加输入上限（如单帧 256KB、单次 feed 8MB）和超限 issue。
4. 增加并发/批量回归：两线程共享 Decoder、100k 帧一次性 feed、10MB 尾随输入。

---

### A-4 告警不可编程、静默截断仍然存在

**证据**

- 异常层级只有 `ProtocolError/EncodeError/DecodeError`（`sl651/errors.py:12-21`）；`DecodeError` 同时表示帧格式、CRC、长度不符、未实现。
- `warnings: list[str]` 共 **46 处** `warnings.append`（SL651 20 + SL427 26），没有 code/severity/offset/element；`errors` 是旁路 list，满 100 条 `pop(0)` 静默丢最旧（`sl651/decoder.py:305-312`、`sl427/decoder.py:1139-1146`），CLI/Web/simulator 均不消费。
- **静默截断仍有活跃路径**：
  - SL651 `_parse_elements` 数据不足/0 字节定义符时直接 `break`（1306-1312），无 warning；实测 0x39 声明 4B、实际 2B 的合法 CRC 帧 → `elements=[]`、`warnings=[]`、`crc_ok=True`。
  - SL651 未知引导符无告警（1271-1273）；未知 AFN 在 SL427 只生成「未知功能码」要素、无 warning（1840-1844）。
  - SL427 C0/81/82 统计雨量尾部 1~3B 静默丢（F-18）；57/58/63/64/65 短数据静默空结果（F-19）。
- v2.9 L-1 已修 SL427 B1/查询响应的一部分静默截断，但 SL651 通用要素路径与 SL427 其他分支未外推。

**影响**

- 调用方无法区分「报文坏 / 数据缺失 / 实现限制」；监控网关会把部分解析结果当完整数据。
- `errors` 既不被 CLI/Web 展示，也没有结构化字段，运维无法告警或定位。
- 「CRC 通过」被误当作「数据完整」，这是本项目历史上反复出现的漏报根因。

**改进方案**

- 定义 `Issue(code, severity, message, offset, element_code, source)`；`DecodedMessage.issues` 替代自由字符串 `warnings`，保留 `warnings` 兼容别名。
- 细分异常：`FrameFormatError / IntegrityError / UnsupportedFeatureError / TruncatedDataError`。
- 所有「少数据/未知码/未实现/填充/重组歧义」必须产生 `TRUNCATED/UNKNOWN/UNSUPPORTED/AMBIGUOUS` issue；`strict=True` 时其中 High 级直接抛异常。
- 解析器统一返回 `(elements, consumed)`，禁止裸 `break`；补「合法 CRC + 截断要素」「未知 guide/AFN」「0 字节定义符」契约测试。

---

### A-5 无注册表/单一真源：新增 AFN 或要素要改 5~6 处，且存在死元数据

**证据**

- SL427 分派是 **31 个 `if/elif afn_hex ==` 分支**（26 个 elif），集中在 `sl427/decoder.py:1577-1844`；新增 AFN 还要改 `AFN_MAP`（`constants.py:25`）、`_parse_query_response`（757-956）、`_parse_control_response`（959-1054）、encoder 方法、测试、`project.md` 能力矩阵。
- SL651 同一概念多份表：`SL651_ELEMENTS` 132、`SL651_ASCII_ELEMENTS` 130、`SL651_ELEMENT_DEFS` 127、`SL651_PARAM_DEFS_D4` 137、`SL651_PARAM_NAMES` 142，另有 131 行 fixture；名称/单位在 HEX/ASCII/fixture 各存一份。
- 死元数据（全库 0 引用）：`AFN_DATA_LEN`（`sl427/constants.py:99`）、`AFN_NO_AUX`（240）、`AFN_PW_TP`（242）、`WATER_QUALITY_PARAMS`（169）、`PW_LEN`（245）；`AFN_TP_ONLY` 仅注释提及（241）。注释自认「编解码器按各便捷方法内联长度，未直接引用」。
- `SL651_ASCII_ELEMENTS_G` 仅测试引用（`constants.py:430`、`test_constants_spec.py:72`），生产解析 0 使用；`_ASCII_CASEFOLD` 在 import 时快照（`sl651/decoder.py:278`），外部注册新 ASCII 码不会生效。
- 54H 位图错表（F-11）就是「同一张表两套真源」的直接后果：A0H 用 `RT_KINDS_QUERY`，54H 用 `CTRL_FUNC_MAP`，测试按错误输出回填。

**影响**

- 扩展只能改源码；手抄表与测试 fixture 互为「真源」，计数/名称已多次漂移。
- 死常量让读者误以为有统一校验；实际 AUX/长度策略内联在各调用点。
- 能力矩阵与实现不一致（F-23）无法自动发现。

**改进方案**

1. 单一 `ELEMENT_DEFS`（code→name/unit/kind/len/dec/ascii/sensitive）由 JSON/YAML 生成；HEX/ASCII/D1/D4 视图从同一数据派生。
2. `register_element()` / `register_afn()` + `{afn: handler}` / `{afn: schema}` 注册表；未知 AFN 走统一 `unsupported` handler。
3. AUX/长度元数据必须被编解码器真正引用，或删除；`MappingProxyType` 冻结表；casefold 每次查找或注册时重建。
4. `SpecInfo(name, edition)` 进入结果和注册表；能力矩阵由 handler 注册表生成，禁止手写 ✅/—。

---

### A-6 模拟器应用层锁死 SL651：生命周期、时间模型与协议适配都不可复用

**证据**

- `simulator/engine.py:10` 直接 `from sl651 import SL651Encoder`；`StationRunner` 只调用 `build_timing_frame`/`build_alarm_frame`；simulator 全目录 **0 处 SL427**；`BaseStation.generate_elements` 返回 SL651 专用 `[(guide,value,len,dec)]`。
- 加报靠 `hasattr('is_raining'/'check_alert_trigger'/'get_alert_trigger')`（76-88），不在 ABC 中；新站点缺方法时静默 `raw_triggered=False`。
- `SimulatorEngine.start()` 永久阻塞，只捕获 `KeyboardInterrupt`（140-149）；`stop()` 设置 runner 事件并 `join(timeout=2)` 后关闭 sender（151-157），但**没有让 start 的 `while True: time.sleep(1)` 退出**。实测 `stop()` 后 start 线程仍 `alive=True`。
- 时间模型：`station.advance(int(interval/60) or 1)`（100）；`RainGenerator.next()` 每调用一次减 1 分钟、加一次 `rain_intensity`（80-94）。默认 300s 时，10~120「分钟」降雨实际持续 50~600 分钟，雨量累计偏小 5 倍；`interval=10s` 时 `advance` 仍 1 分钟/次，模拟时间 6 倍速（见 F-27/F-30）。
- 每站点线程同步 `sender.send`；MqttxSender 每条消息 `subprocess.run` 启动 Node 进程（65-99）；`TcpSender` 共享锁，慢对端阻塞所有站点。

**影响**

- SL427 无法模拟；新站点类型必须知道魔法方法；引擎不可嵌入、不可单步测试；非 1 分钟间隔的数据物理意义错误。
- 模拟器产出不能作为「可信数据源」用于联调/演示；容器/systemd 的 SIGTERM 无法优雅停止。

**改进方案**

- `Measurement` 统一数据模型 + `ProtocolAdapter`（`encode_timing/encode_alert/encode_heartbeat`）注入 `StationRunner`；`AlertPolicy` ABC 替代 `hasattr`。
- `SimulatorEngine.run_once(now)` + 非阻塞 `start()/stop()`（`_running` Event），拒绝二次 start；运行中 `add_station/remove_station` 生效；SIGTERM handler。
- 生成器接收 `elapsed_minutes`，按 `rate * elapsed` 累计；统计窗口按注入时钟/自然日对齐；注入 `clock` 和 `random.Random(seed)`。
- 发送器改为 worker+队列/持久 MQTT 客户端；站点线程只入队；发送失败有计数、退避和健康状态。

---

### A-7 工程化与测试架构：不可安装、12 个手工脚本、断言不足、CI 门禁缺失

**证据**

- 仓库无 `pyproject.toml`/`setup.py`/`setup.cfg`；全库 **19 处 `sys.path.insert`，15 个文件**；CLI/Web/每个测试都靠改路径导入；`requirements.txt` 把核心与可选组件混在一起，`flask` 无版本约束。
- `tests/run_all.py:17-30` 手写 12 条 `SUITES`，不自动发现；`test_sl651.py` 手写 61 项列表；12 个套件复制 `FAILURES/main/try-except` 约 30 行；README 的 61/10/13/21 计数全部手工维护。
- 断言强度不足：充值量测试只断 CRC、只打印字节；有符号水位只断「要素存在」；旧方言只断 `len/crc`；54H 测试按错误表断言；SL427「下行帧解码」测试只断言有一条摘要。用变异脚本把 `build_set_recharge` 金额忽略、把 `_parse_signed_bcd` 负号去掉，两个测试仍 PASSED。
- CI 只做 `pip install -r requirements.txt` + `python -B tests/run_all.py`（`.github/workflows/ci.yml:25-30`）；无 lint/type/coverage/timeout/pip cache/wheel 构建；矩阵仅 3.10~3.12，本地开发 3.14 未覆盖；`flask` 未锁定。
- 变异测试只断言「不抛未受控异常」，没有挂起检测；`run_all` 无 per-suite 超时，CI 无 `timeout-minutes`。

**影响**

- 无法 `pip install`，只能克隆后 `cd sl651-toolkit`；依赖不可复现；无 lint/type 门禁，A-1/A-2 类重构没有安全网。
- 「CI 绿」不代表行为正确；新增测试不会被 `run_all` 发现，删用例也不会触发计数断言。
- 测试直接依赖 32 处私有符号/私有状态，重构先坏测试。

**改进方案**

- `pyproject.toml` + `src/` 布局 + extras `[yaml]`/`[web]` + `console_scripts`；移除 `sys.path` hack。
- 迁 pytest + `conftest.py` fixtures/parametrize/markers；`run_all.py` 变薄封装；CI 输出 JUnit、覆盖率、lint、type check，加 `timeout-minutes: 10` 和 3.13 矩阵。
- 关键契约使用**数值级/字节级**断言；充值量、符号、旧方言、54H、SL427 下行必须补；把 54H/下行这类「固化错误口径」的测试先改红再修。
- 引入 property-based/differential/mutation 测试；至少对金额、符号、均匀报分组、FFxx 子功能做变异。
- 测试分层：`core_sl651/ core_sl427/ integration/ cli_web/`；核心套件只依赖标准库。

---

### A-8 安全边界：秘密进入数据模型，脱敏只在展示层做

**证据**

- `SL651Decoder.to_dict()` 原样输出 `password`（`sl651/decoder.py:78`）；`49H` 下行帧把「旧密码/新密码」作为普通 `ElementValue`（1108-1165）；`40H/42H` 参数 `03` 密码、`SL427 96H` 修改密码响应、SL427 下行帧 `raw` 摘要都可能包含密码/PW。
- CLI `_sanitize_dict()` 只处理顶层 `password/center_addr/station_addr/addr`（`tools/decode_cli.py:143-154`）；`elements` 原样输出。Web `frame_info()` 只把顶层密码换成 `****`（`web/app.py:448-449`），`elements` 原样返回。
- Web 还原样返回完整中心站/遥测站地址（`frame_info:442-447`），与 CLI 的 `**`/`00********` 脱敏口径相反。
- `MqttxSender` 把 MQTT 密码放 `-P`、把**整帧**（含 SL651 密码、站址、观测值）放 `-m`（`simulator/sender.py:67-76`）；仅给 password 不给 username 时 `-P` 根本不传（75-76）；无 TLS/mTLS；示例 `examples/stations.yaml` 用匿名 broker + `password: 0`。

**影响**

- 面向截图/工单/日志的默认脱敏被 `elements` 和地址绕过；库消费者拿到明文密码；同机用户可通过 argv/`ps` 读取 MQTT 与 SL651 凭据；仅 password 场景假认证。
- 安全评审若只看 CLI 顶层字段会误判为「已脱敏」。

**改进方案**

- `RedactionPolicy` 放到 `common/`，在序列化边界统一应用；`ElementDef.sensitive=True` 标记密码/PW 类要素；`to_dict(redact=True)` 默认脱敏，CLI/Web 共用，`--show-secrets` 才显示。
- Web 默认遮蔽地址；需要原始值时显式开关。
- MQTT 改为 paho 或 0600 配置文件/环境变量，避免 argv；支持 `--password-file/--password-stdin`；`password` 存在但无 username 时报错或显式传空用户名。
- 增加 MQTT TLS/mTLS 参数；示例改成占位符并注明「生产必须改」；`password==0` 打 WARNING。

---

### A-9 版本/规约/文档缺少单一真源

**证据**

- `__version__` 只在 `sl651/__init__.py:46`；`sl427` 无版本；Web 用 SL651 版本代表整个工具包（`web/app.py:430`）；无 `SPEC_VERSION`/edition 字段，规约年份只出现在 docstring。
- `project.md` §3.2 把 SL427 A0/A1/A2 的「解码」标为 ✅（228-230），但 `_parse_data_field_impl` 对所有下行帧提前返回、只输出「下行报文」摘要（1563-1572）；§8 又写「下行参数/查询帧解码」未实现。同一文档自相矛盾。
- `project.md` 把 `FFxx` 标为「双字节 AFN 扩展 ✅」（239），实际解码器把第二字节当数据域（F-10）。
- 根 README 仍写「10 套件」且「跑全部测试」命令只跑主套件（README.md:16,31-32）；`project.md` §2.5 写「正文长度不匹配 → DecodeError」，但 SL651 `decode()` 对尾随输入宽容（A-3）。
- `LICENSE` 第 189 行仍是 Apache 模板 `Copyright [yyyy] [name of copyright owner]`；无 `NOTICE`；README 仅以「致谢」提到 njnrs，未说明参考范围/许可。

**影响**

- 使用者按矩阵以为能回显/校验下行命令，实际拿到原始摘要；按根 README 只跑 1/12 套件；再分发时版权归属不清。
- 文档计数/能力声明与实现漂移，是历史多轮审计反复出现的「文档自述不可信」根因。

**改进方案**

- 能力矩阵由注册表/测试生成；文档中的「✅/—」不允许手写。
- 版本单一来源于包元数据；`sl427.__version__` 与 `SPEC_VERSION` 独立；`to_dict` 增加 `protocol`/`spec_edition`/`schema_version`。
- 根 README 改为 12 套件和 `run_all.py`；`project.md` 的 DecodeError 描述与宽容策略对齐（或明确 strict/tolerant）。
- 补 `NOTICE`/版权行；明确 njnrs 仅为思路参考、未复制代码。

---

## 三、模块功能缺陷

> 严重度：**Critical** 数据全量静默丢失；**High** 数据错误/静默丢组/不可停止；**Medium** 可观测/边界/特定输入错误；**Low** 文档/UX/低概率。
> 每条给「实测」或「代码审阅」；未标注实测的均为静态确认。

### 3.1 SL651

#### F-01（High）0x31 均匀报从第 2 组起可能整体错位/丢失，且无 warning

**位置**：`sl651/decoder.py:1337-1345`（分组启发式）、`1349-1374`（`_consume_uniform_groups`）。

**证据/复现**

- 分组守卫把「下一组数据的第一个字节」当作潜在要素引导符：
  ```python
  nxt = hex_str[pos:pos + 2]
  if nxt not in C.SL651_ELEMENTS and nxt not in ("f0", "f1", "ff"):
      _consume_uniform_groups(...)
  ```
- 0x38 电池电压 2B/2 位小数，值 12.00 编码为 `1200`，下一组首字节 `12` 恰好是表 C.1 的「30cm 土壤含水量」引导符 → 守卫拒绝消费后续 11 组。实测 12 组电压只返回 **1 组**，`warnings=[]`。
- 负数同样触发：SL651 负数用 `0xFF` 前缀；守卫把 `ff` 当作 FF 自定义要素，后续组被当新标识符。实测全负/正负混合 12 组只返回 3~6 个错乱要素（`FF00`/`00`），无 warning。
- 即使守卫放行，`_consume_uniform_groups` 调 `_safe_bcd_val(raw, f_dec, False)`，硬编码 `is_neg=False`，负值会被解析成 `-` 或错值。

**影响**：0x31 是规约的等间隔时段报文，电压/负水位并非罕见；数据被静默截断/错位，CRC 仍通过，下游会把部分数据当完整数据入库。

**改进**：HEX/BCD 均匀报按表 30 只编列 1 个要素，解析完首组后应按剩余长度**无条件**消费重复组（只校验整除 + 余数 warning），不要用「首字节像不像引导符」猜；重复组按定义符的 `is_neg` 支持负数；补 0x38 12 组、0x39 全负、余 1B 三个测试。

#### F-02（Medium）旧方言 `01 01` 帧可被 `feed()` 提取，但正文被当 ASCII 解析，要素全丢

**位置**：`sl651/decoder.py:857`（`is_ascii = frame[0] == SOH`）、`943-945`（`elif is_ascii:` 走 `_parse_ascii_elements`）、`sl651/encoder.py:199`（`ascii_mode=True` 产双 SOH + 二进制正文）。

**证据/复现**

```python
body = enc.build_timing_body([(0x39, 12.345, 4, 3)])
legacy = enc.build_frame(0x32, body, ascii_mode=True)   # 01 01 + 二进制头/正文
r = SL651Decoder().decode(legacy)
# r.encoding == "ASCII", r.crc_ok == True, r.elements == [], warnings == []
```

v2.5 L-2 修了 `feed()` 的**提取**，测试 `test_legacy_ascii_feed_and_garbage_resync` 只断言 `len(out)==1 and crc_ok`，没有断言 elements，因此该残余缺陷一直假绿。

**影响**：编码器自己的废弃产码无法被自家解码器还原；现场旧厂商双 SOH 设备的帧被「成功解码」为空要素，属于静默数据丢失。

**改进**：`is_ascii = frame[0]==SOH and not legacy`；legacy 继续走二进制正文解析，`encoding="LEGACY"` 或至少加 warning；若决定不支持，`decode()`/`feed()` 应显式抛 `UnsupportedFeatureError`，不能返回空要素。补「legacy 编→解 要素值相等」测试。

#### F-03（Medium）0 字节定义符会静默截断后续所有要素

**位置**：`sl651/encoder.py:17-26`（允许 `data_len=0`）、`sl651/decoder.py:1306-1312`（`if not raw_hex: break`）。

**证据/复现**

```python
body = enc.build_timing_body([(0x39, 1.0, 0, 0), (0x38, 12.5, 2, 2)])
r = SL651Decoder().decode(enc.build_frame(0x32, body))
# elements == [], warnings == [], crc_ok == True
```

**影响**：调用方一次传错 `data_len=0`，后续电压/雨量全部静默消失；解码器对畸形定义符也没有 issue。

**改进**：编码器对「值型要素」拒绝 `data_len=0`（如 `_encode_bcd` 要求 ≥1/负数 ≥2）；解码器遇到 0 字节定义符时记录 `TRUNCATED/INVALID_DEF` issue 并停止，而不是裸 `break`；补测试。

#### F-04（Medium）非法日历时间被显示成「合法时间」，无告警

**位置**：`sl651/decoder.py:102-117`（`_fmt_bcd_time_sec/nosec` 只做整数格式化，无月/日/时校验）。

**证据/复现**：把定时报发报时间改成 `26 13 40 ...`（月 13、日 40），CRC 重算后：

```text
tx_time_display = "2026-13-40 20:52:02"   crc_ok=True   warnings=[]
```

SL427 `_fmt_time_427` 至少会返回 `无效时间(...)`；SL651 无任何占位。2 月 31 日同理。

**影响**：非法时间以合法字符串进入时序库/图表；与项目 v1.2.6 对 SL427 的修复标准不一致。

**改进**：抽共享 `decode_bcd_time()`，用 `datetime.date()` 校验年月日 + 时/分/秒范围；非法返回 `无效时间(hex)` 并写 issue；SL651/SL427/63H/B1 全部走同一入口。

#### F-05（Medium）编码器只校验「值」，不校验容器形状，畸形入参泄漏 `ValueError/TypeError`

**位置**：`sl651/encoder.py:230-234`（`for guide,value,data_len,decimals in elements`）、`sl427/encoder.py:379-400`、`:424-446` 等。

**证据/复现**

```python
enc.build_timing_frame([(0x39, 1.0, 4)])          # ValueError: not enough values to unpack
enc.build_timing_frame([(0x39, 1.0, 4, 3)], ...)  # 正常
enc.build_timing_frame(None)                      # TypeError
e427.build_set_level_limits([(1.0, 2.0)])         # ValueError
e427.build_set_water_quality(0x19, [(1, 2, 3)])   # ValueError
```

项目文档/测试宣称编码器非法输入统一 `EncodeError`；`test_encoder_invalid_inputs` 只覆盖值级错误，未覆盖元组长度/容器类型。

**影响**：跨包 `except EncodeError` 失效；调用方看到的是未受控异常，违背 v1.4.0 建立的异常契约。

**改进**：所有公开编码入口先做容器形状校验（list/tuple、长度、元素类型），统一包装为 `EncodeError`；把 `elements` 改成 `Sequence[ElementSpec]` 或在入口 `normalize_elements()`；补畸形元组/None/生成器测试。

#### F-06（Low）编码失败仍推进流水号，且串号不可注入

**位置**：`sl651/encoder.py:123`（`_serial` 随机种子）、`163-169`（先自增后校验 body 长度）、`611-637`（ASCII 同样）。

**证据/复现**

```python
before = enc._serial
try: enc.build_frame(0x32, b"x"*5000)
except EncodeError: pass
after = enc._serial   # +1，下一次成功帧跳过该号
```

**影响**：失败编码造成串号空洞；串号基于 `datetime.now()` 不可复现，测试无法断言；共享 Encoder 时无锁。

**改进**：先完成全部校验/正文构造，再分配串号；构造器接受 `initial_serial`/`serial_factory`；明确线程封闭或加锁。

#### F-07（Low）`build_query_body()` 只返回正文，文档却把它列成 3AH 下行帧

**位置**：`sl651/encoder.py:385-410`；`docs/project.md:178`、`sl651/README.md:91`。

**证据**：`build_query_body([0x39,0x38])` 返回 4B 正文 `39233812`，不是完整帧；直接 `SL651Decoder().decode(返回值)` 抛「报文太短: 4 字节」。文档表格把它与 `build_*_frame` 并列，标注功能码 3AH/方向下行/结束符 ENQ，但没有 `build_query_3a_frame()`。

**影响**：使用者按文档调用得到正文，误当帧发送/解码；必须自己记得 `build_frame(0x3A, body, direction=DOWNLINK, end_marker=ENQ)`。

**改进**：新增 `build_query_frame_3a(guides)`（或 `build_query_body` 改名 `build_query_3a_body`），文档明确「正文」；补「3AH 完整帧可解码」测试。

#### F-08（Medium，能力不对称）编码器没有 SYN 多包/ASCII 下行构造器

**位置**：`sl651/encoder.py:126-205`（`build_frame` 单帧、`body_len>4095` 抛错）、`611-655`（`build_ascii_frame` 固定上行/无 SYN）、`sl651/decoder.py` 的 `feed()` 支持 SYN/ASCII SYN。

**证据**：解码器可重组 SYN/ETB/ASCII 多包；编码器无法生成 SYN 包头、无法生成 ASCII 下行、无法生成 >4095B 正文。`project.md` 只把「多包」记为解码能力，但 README 宣称「上行/下行全功能编解码」。

**影响**：图片/批量数据/长正文无法由本工具构造；编码→解码往返在长报文上不成立；「全功能」声明过宽。

**改进**：补 `build_syn_frame`/`build_ascii_syn_frame`/`build_ascii_downlink`，或把 README 能力矩阵改为「解码支持多包，编码单帧」；补长正文往返测试。

#### F-09（Medium）`decode()` 对尾随数据宽容但 `frame_length` 记为输入总长，且无 warning

**位置**：`sl651/decoder.py:900-910`（CRC/长度只校验到 `etx_pos`）、`:1009-1011`（`frame_length=total`）、`:980`（`byte_map` 遍历整个输入）。

**证据/复现**

```python
f = enc.build_timing_frame([(0x39, 1, 4, 3)], datetime(2024, 1, 1))  # 46B
r = SL651Decoder().decode(f + b"\xDE\xAD\xBE\xEF")
print(r.crc_ok, r.frame_length, len(r.elements))
# → True 50 1   （实际帧长 46，frame_length 报 50）
```

v2.1 R3 曾明确「尾部多余字节/结束符不校验」是兼容福建样本的宽容策略，本项不反对宽容本身；问题是公共 API 没有 `strict` 选项、`frame_length` 语义失真、`byte_map` 按输入总长放大（1MB 尾随 → 5MB 字符串/0.437s），调用方无法区分「帧长」与「本次输入长度」。

**改进**：`decode(frame, strict=False)`；`frame_length` 始终为实际帧长，另设 `input_length`；`byte_map` 只覆盖实际帧；文档明确宽容/严格策略；补尾随帧/尾随垃圾测试。

### 3.2 SL427

#### F-10（High）FFxx 用户自定义 AFN 的第二字节被当成数据域，整体错位

**位置**：`sl427/decoder.py:1424-1428`（`afn = bytes_list[offset]; offset += 1`）、`1801-1821`（FF 分支只剥尾部 Tp）、`docs/project.md:239`（FFxx ✅）。

**规约依据**：SL427-2021 §6.3.3.6（行 550-551）：「用户自定义 AFN 由 2 字节组成，第 1 字节固定 0xFF，第 2 字节用户自定义」；§7.6/表 55 进一步定义。

**证据/复现**：FF + 子功能 `01` + 水位 4B `45 23 01 00` + Tp：

```text
afn=0xFF afn_name=用户自定义
elements=[('水位','1234.501','01452301'), ('观测时间','2026-01-01 00:00:00',...)]
warnings=['参数字段 5B，已解析 4B，剩余 1B 未展开']
```

正确值应为 12.345；子功能字节被算进水位，导致错值 + 尾随 warning。

**影响**：所有 FFxx 自定义帧整体错位/错值；文档宣称双字节扩展 ✅，实现不支持；编码侧也无法表达 `sub_afn`。

**改进**：AFN 模型改为 `afn: int` + `sub_afn: int|None`（或 `bytes`）；首字节 0xFF 时消费第 2 字节并按 `(0xFF, sub)` 分派；未知子功能降级原始摘要 + issue；编码侧增加 `build_user_defined(sub_afn, data)`；补 FFxx 往返测试。

#### F-11（High）54H 响应位图用错表，整体错位一格；测试固化了错误口径

**位置**：`sl427/decoder.py:823`（54H 调 `C.CTRL_FUNC_MAP.get(i)`）；对照 A0H 正确使用 `C.RT_KINDS_QUERY`（1026）；`tests/test_sl427_query_afn.py:89-95`。

**规约依据**：表 23（D0 雨量、D1 水位、D2 流量…）；`CTRL_FUNC_MAP` 是控制域「命令与类型码」表（0x00 确认、0x01 雨量、0x02 水位…），不是表 23。

**证据/复现**

```text
AFN=54 mask=0x0005 → [('实时数据种类','确认/应答、水位')]
AFN=A0 mask=0x0005 → [('需查询的实时数据种类','雨量、流量(水量)')]
```

测试注释写「bit0 确认/应答, bit2 水位」，断言「水位」，把错误映射固化。

**影响**：54H 查询响应所有数据种类静默错标（bit15 备用显示「水压」）；下游按种类取数全错；同一张表在解码器内两套真源。

**改进**：54H 改用 `RT_KINDS_QUERY`；抽 `_bitmap_names(mask, table)` 统一 A0/53/54/A1；测试期望值改为表 23 原值，并加 A0/54 同 mask 一致性断言。

#### F-12（High）0xAA/0xFF 缺测哨兵无差别套用到 BIN 位图/计数字段，合法值被吞

**位置**：`sl427/decoder.py:117`（水质位图 `_is_fill(data[:5])`）、`794/818`（53/54 位图）、`1021/1032`（A0/A1 位图）、`863`（60H 码长）、`878`（5D 事件计数）。

**证据/复现**

```text
水质：合法 5B 位图 AAAAAAAAAA（20 位）→ 只产 1 个「水质参数 '-'」，warnings=[]
60H：code_len=0xAA（170s 合法）→ ['-' ]；0xFF（255s）同样
A0：mask=0xAAAA（合法组合）→ ['-']
A1：mask=0xAAAA + 14 个间隔 → 种类 '-'，间隔正常
```

**影响**：合法 170/255 中继码长、合法 20 参数水质、合法位图全部丢值；这是 v1.3.2「填充全分支」的过度外推。

**改进**：按字段语义区分 fill：仅 BCD 测量值可用 AA/FF；BIN 位图/计数/0~255 码不判 fill；整段缺失用长度/上下文判定；补上述三组反例测试。

#### F-13（High）DIV 重组「出现 DIVS=1 即完成」：陈旧高分片 + 新末片可拼成 `crc_ok=True` 的错误报文

**位置**：`sl427/decoder.py:1259-1298`（key 只有 dir/addr/afn/func_code；`complete=all(i in group)`）；`group.clear()` 只在同一 DIVS 内容变化时发生。

**证据/复现**：A 的高分片 `DIVS=2` 到达后 A 的前片丢失；B 的末片 `DIVS=1` 到达（B 前片也丢失）。两者 key 相同，直接满足 `{1,2}`，产出 `reassembled=True, crc_ok=True` 的混合报文。实测混合后 B0 解析出 0 条业务数据 + alarm/state，`warnings` 只有「协议无报文标识」的提示。

**影响**：丢包/重放/网络交错下静默产出错误水文数据；历史审计把该 key/顺序判为「正确」，但完成判据本身没有报文世代或歧义标记，warning 是唯一防线。

**改进**：增加 `reassembly_ambiguous`/`confidence`，歧义组不得 `crc_ok=True`；提供 `strict_reassembly` 策略（陈旧组遇到 DIVS=1 直接丢弃并记结构化错误）或 `feed(data, session_key)` 由上层提供报文标识；文档明确协议层不可完全判定。

#### F-14（Medium）`build_set_water_quality` 值按调用顺序写、解码按位号升序读，乱序入参静默换值

**位置**：`sl427/encoder.py:424-446`（先按 `params` 置位，再按原序写值）、`sl427/decoder.py:144-171`（按 `range(40)` 升序消费）。

**证据/复现**：`params=[(1,6789),(0,12345)]` 编码后直接解析（59H/5AH 同一数据结构）：

```text
数据：03 00 00 00 00 + 89 67 00 00 + 45 23 01 00
解码：水温=678.9，pH=123.45
期望：水温=1234.5，pH=67.89
```

**影响**：调用者按 dict 自然顺序/任意顺序传参，水质值整体交换；现有测试只传升序所以通过。

**改进**：`params` 改为 `Mapping[int,int]` 或写入前按 bit 排序；重复 bit 抛 `EncodeError`；用 `WATER_QUALITY_SPECS[bit]` 校验值域/小数位；补乱序、重复 bit 往返测试。

#### F-15（Medium）DIV 重组路径 `_format_addr` 的 `ValueError` 从 `feed()` 裸泄漏

**位置**：`sl427/decoder.py:1327`（`_decode_div_reassembled` 直接 `_format_addr(addr_bytes)`）、`feed()` 只 `except DecodeError`（1193-1195）。

**证据/复现**：两片 B0，地址首字节 `0x1A`（非法 BCD），CRC 正确：

```text
ESCAPED ValueError 无效 BCD 字节: 0x1A
errors=[]
```

**影响**：违反 `feed()`「坏帧进 errors 通道」契约；长驻接收进程可被一个 CRC 合法、地址非法的分帧直接打断；`dropped_frames` 不计数。v2.8 M-2 只保护了数据域，元数据格式化仍在边界外。

**改进**：`_decode_div_reassembled` 整体套用 feed 的受控边界；`_format_addr` 改为 `safe_format_addr() -> (text, issue|None)`；DIV fuzz 增加「CRC 正确 + 地址非法 BCD」样本。

#### F-16（Medium）SL427 `feed()` 在分包边界丢弃「68 L」半帧，合法帧静默丢失

**位置**：`sl427/decoder.py:1212-1217`（扫描不到 `68 L 68` 时 `return None, n`，把尾部 `68 L` 一起消费；只有 `n<3` 才保留）。

**证据/复现**：1 字节前导垃圾 + 合法帧，把帧从第 3 字节切开（`垃圾 + 68 + L`）：

```text
out=0, errors=[], _buf 为空
```

**影响**：TCP/串口任意分片都可能在 `68 L` 处丢整帧，且无任何可观测信号；长驻接收端随机丢数。

**改进**：无完整起始符时保留末尾最多 2 字节（若可能是前缀），返回 `n-2`；增加「每个切分偏移 + 前导垃圾」的流式测试。

#### F-17（Medium）C0/81/82 的 0x0E 统计雨量尾部 1~3B 静默丢弃

**位置**：`sl427/decoder.py:523-545`（`while pos+4 <= len`，不返回 consumed/warning）；调用点 1602/1623/1685/1705。

**证据/复现**：4B 雨量 + 3B 尾随 → 只产 1 条统计雨量，`warnings=[]`。

**影响**：截断数据不可见；与 README「查询响应尾随字节留 warning」「v2.9 不得静默丢弃」政策矛盾。

**改进**：`_parse_statistical_rainfall` 返回 `(items, consumed)`，调用方统一 `_warn_tail()`；补 C0/81/82 尾随 1/2/3B 测试。

#### F-18（Medium）57/58/63/64/65 短数据域静默空结果；65H 短地址与备用字节拼成假地址

**位置**：`sl427/decoder.py:884-905`（57/58/64 只有 `if len(data)>=4`）、`910-911`（63 只有 `>=2`）、`908-909`/`716-746`（65 不校验剩余长度）。

**证据/复现**

```text
AFN 57 data=010203 → elements=[], warnings=[], crc_ok=True
AFN 58 / 63 / 64 同样空结果无 warning
AFN 65 data=01 → 主信道「短信 」无 warning
AFN 65 type02 + 3B 地址 + AAAA → 主信道「IPV4 010203AAAA」（备用字节被吞进地址）
AFN 65 type99 → 主信道 0x99 + 备用信道「短信 020304050607AA」（假地址）
```

**影响**：截断响应被当作「CRC 正确的空报文」进入下游；65H 地址静默错拼，中继/中心站地址可能完全错误。

**改进**：为 50H~65H 建 per-AFN 长度规格表（min/exact/fixed）统一校验；65H 按类型码校验地址长度，未知类型不前进 0 字节盲读；补每个 AFN 的短数据测试。

#### F-19（Medium）时间校验强度不一：63H 接受 25 时/32 日，Tp/51H 接受 2 月 31 日

**位置**：`sl427/decoder.py:631-645`（63H 只 `safe_bcd_to_int`）、`1057-1073`（`_fmt_time_427` 只做范围检查）、`1731-1755`（B1 已用 `date()`）。

**证据/复现**

```text
AFN63 记录 00 25 32 1F 26 → 切换记录「2026-31-32 25:00」，warnings=[]
C0 Tp 2026-02-31 → 观测时间「2026-02-31 00:00:00」，warnings=[]
```

**影响**：非法时间以合法字符串进入入库/时序分析；与 B1 的日历校验标准不一致，说明「修一处漏其余」仍在。

**改进**：抽单一 `decode_bcd_time(fields) -> (text, issue|None)`，统一 `datetime.date()` 校验；63H/Tp/51H/B1 全部走它；补 2/31、25:00、month=31 测试。

#### F-20（Low）A2H 响应不复用 65H 信道解析，同一数据结构两种输出

**位置**：`sl427/decoder.py:1051-1053`（A2 只生成一条 raw）vs `908-909`/`716-746`（65 输出主/备信道）。

**证据/复现**：同一 data `02 01020304050607 AAAA`：

```text
AFN 65 → [('主信道','IPV4 01020304050607'), ('备用信道','无')]
AFN A2 → [('主备信道配置','0201020304050607AAAA')]
```

**影响**：A2H 设置响应不可被程序消费；现有测试断言 raw，锁定不对称。

**改进**：A2 分支直接调用 `_parse_channel_427`（并加长度校验）；补 65/A2 同 payload 断言。

#### F-21（Low）重组消息 `data_len` 语义改变，`crc_calc/crc_recv` 伪 0 且 `crc_ok=True`

**位置**：`sl427/decoder.py:1330-1332` vs `1456-1459`。

**证据**：普通帧 `data_len=L`（含 C+A+AFN+D+AUX）；重组帧 `data_len=len(payload)`（纯 D）；`crc_calc=0, crc_recv=0, crc_ok=True`，没有「逐片校验」的表示。

**影响**：下游用 `data_len` 定位 AUX/数据会错；展示层显示「CRC 0/0 通过」；无法表达 CRC 未知。

**改进**：拆 `user_len/payload_len`；`crc` 改为 `CrcResult|None` 或增加 `crc_scope="fragment"`；`to_dict` 对应字段用 `null` 而非 0；补 CLI/README 说明。

#### F-22（Low）编码器入口信任调用方：空地址静默默认、非法地址/未知信道类型可构帧

**位置**：`sl427/encoder.py:111-112`（`addr_bytes or encode_address()`）、`317-322`（`build_set_addr` 只查长度）、`707-724`（未知类型不校验地址长度）。

**证据/复现**

```text
SL427Encoder(b"").addr_bytes → 1100000100（默认站址）
SL427Encoder(b"\x00"*5).build_heartbeat() → 非法地址照发
build_set_addr(b"\x00"*5) → 构帧成功
build_set_channel(0x04, b"") → 构帧成功
```

**改进**：构造器拒绝空/非 5B，并复用地址格式校验；`build_set_addr` 校验地址；未知信道类型显式抛 `EncodeError`（或 `allow_reserved=True` 才放行）。

#### F-23（High，能力/文档）SL427 下行解码 0 覆盖，但能力矩阵标 ✅

**位置**：`sl427/decoder.py:1563-1572`（所有下行帧提前返回一条「下行报文」摘要）；`docs/project.md:228-230`（A0/A1/A2 解码 ✅）、`project.md:584`（P4 又说未实现）、`sl651-toolkit/README.md:5`（「上行/下行全功能编解码」）。

**证据**：53 个 `build_*` 方法中 24 个无参；对其中 23 个下行帧调用 `decode()`，22/23 只得到 `['下行报文']` 一条摘要（唯一例外是 heartbeat，但它不是下行）。`test_sl427_downlink` 只断言 `len(elements)>=1`，把摘要当「解码成功」。

**影响**：使用者按矩阵以为能回显/校验下行命令，实际拿到原始摘要；中心站侧无法做命令审计；README 的「全功能」不成立。

**改进**：按下行 AFN 用 `CTRL_FUNC_MAP` + 长度规格解析 D（至少回显 func/PW/Tp/关键字段）；或把矩阵改成「—」并加 `DOWNLINK_DATA_NOT_PARSED` issue；统一 README/project/handoff 措辞；补「每个 build_* 编码→解码关键字段」表驱动测试。

#### F-24（Medium）分帧组 warnings 无上限且不计入缓存预算，TTL 被刷新导致内存无界

**位置**：`sl427/decoder.py:1273-1275`（每次 DIVS 内容变化 append）、`1343-1364`（`_pending_max_bytes` 只统计 frame；`meta["updated"]=now` 每次刷新）。

**证据/复现**：同一 key 连续 5000 个不同 `DIVS=2`：

```text
groups=1 warnings=4999 total pending bytes=19 errors=[]
```

**影响**：单个未完成组可无限增长；超时淘汰时 `"；".join(warnings)` 还会把巨量文本复制进 `errors`；长驻接收端可被内存耗尽。

**改进**：warnings 限长（保留前 N 条 + 计数）；元数据字节计入 `_pending_max_bytes`；TTL 用 `created` 或首次 seen；重复冲突只记一次结构化 error；补 20k 上限测试。

### 3.3 模拟器与 CLI

#### F-25（**Critical**）`mqttx` 连接失败仍返回 rc=0，`MqttxSender.send()` 判为成功，全量静默丢数

**位置**：`simulator/sender.py:79-88`（`if result.returncode != 0` 才失败）。

**证据/复现**

```bash
$ mqttx pub -t t -h 127.0.0.1 -p 1 -m hi -q 0; echo rc=$?
- Connecting...
✖ Error: connect ECONNREFUSED 127.0.0.1:1
rc=0
$ python3 -c "from simulator import MqttxSender; print(MqttxSender('127.0.0.1',1,timeout=5).send('7E7E00','0000000001'))"
True
```

`SimulatorEngine` 因此持续打印「已发送」，而 broker 不在/端口错/网络断时一条也发不出去；0x33 加报同样丢。现有测试只用恒 True 的 `RecordingSender`，完全覆盖不到。

**影响**：模拟器最核心的「发送成功」语义失真；所有依赖它做联调/演示/压测的场景都会误判。

**改进**：不以 rc 判成功；解析 mqttx stderr 的 `Error/ECONNREFUSED/ECONNRESET/Not authorized`，或以 CONNACK/PUBACK 为准（换 paho）；成功路径要求 `-q 1` PUBACK；发送器维护 connected 状态、失败计数和退避；补「broker 不可达 → send False + 不打印已发送」测试。

#### F-26（High）雨量累计/降雨事件按「调用次数」而非分钟推进，默认 5 倍偏小

**位置**：`simulator/generators.py:57-103`（`next(tick)` 每次加一次 `rain_intensity`、`rain_remaining_minutes -= 1`）；`simulator/engine.py:100`（每次调用 `advance(int(interval/60) or 1)`）。

**证据/复现**：`RainGenerator(raining=True, rain_intensity=1.0, rain_remaining_minutes=1000)`，按 300s 间隔调用 tick=0/5/10/15：

```text
tick 0  daily 1.03  total 1.03
tick 5  daily 2.01  total 2.01
tick 10 daily 3.02  total 3.02
tick 15 daily 4.03  total 4.03
期望 15 分钟 1mm/min = 15mm；实际 4.03mm
```

10~120「分钟」降雨实际持续 50~600 分钟（每次减 1，不是减 elapsed）；小时/日累计同样偏小 5 倍。

**影响**：模拟器产出的 0x1F/0x1A/0x20/0x26 雨量在物理上错误；联调时告警阈值/累计逻辑会被错误数据验证。

**改进**：生成器接收 `elapsed_minutes`，按 `rate * elapsed` 累计，`rain_remaining_minutes -= elapsed`；或引擎按分钟多次调用生成器；补 10s/90s/300s 三档数值级测试。

#### F-27（High）引擎生命周期不可控：`start()` 停不下来、重复 start 双发、运行中加站无效

**位置**：`simulator/engine.py:140-149`（`while True: time.sleep(1)`，只捕获 KeyboardInterrupt）、`42-49`（runner.start 无幂等）、`151-157`（stop 只 join、不通知 start）。

**证据/复现**

- `engine.stop()` 后 `start()` 线程仍 `alive=True`（实测）。
- 连续 `start()` 两次：1.6s 内 7 帧 → 14 帧；两个 runner 线程共享同一 `_serial`/`_alert_active`。
- 运行中 `add_station()`：只新增 runner 对象，不会启动线程；新站永不出帧。
- `stop()` 在 `join(timeout=2)` 后关闭 sender，在途发送线程仍可能运行；慢站点 stop 可耗时 5.5s。

**影响**：库使用者无法停止/重启；容器 SIGTERM 无清理；重复 start 双发；动态增删静默 no-op。

**改进**：`start()` 维护 `_running` Event 并返回句柄；`stop()` set 后 join 全部线程且让 start 等待循环退出；拒绝二次 start；运行中 add 自动起线程、增加 remove；SIGTERM handler，stop 幂等。

#### F-28（High）发送器致命错误使站点永久死亡，主进程仍空转；CLI 的 `except SendError` 是死代码

**位置**：`simulator/engine.py:101-103`（SendError → break）、`:140-149`（不检查 is_alive）；`tools/simulate_cli.py:217-221`、`:315-319`。

**证据/复现**：`PATH` 中没有 mqttx 时启动 CLI：

```text
ERROR ... 发送器致命错误，站点停止: 未找到 mqttx 命令
（进程 6s 内不退出，kill 后 rc=-9）
```

主线程的 `except SendError` 永远收不到子线程异常；`StationRunner._run` 已死，`SimulatorEngine.start()` 继续 `while True`。

**影响**：缺 mqttx/鉴权失败等致命错误后，站点永久死亡，主进程仍显示「运行中」；多站配置可全部死亡而无人知；无法用退出码告警。

**改进**：引擎维护 `last_ok/last_error/失败计数`；失败重试 + 退避；连续失败让引擎返回非零；SendError 统一视为致命并由引擎汇总；去掉死 except 或改为引擎状态检查。

#### F-29（Medium）`interval` 量化/无下限：`interval=0` 忙循环、10s 快 6 倍、90s 慢 0.67 倍

**位置**：`simulator/engine.py:100`（`int(interval/60) or 1`）、`:106`（`wait(interval)`）；`tools/simulate_cli.py:77-79`（仅校验 >0）。

**证据/复现**

```text
StationRunner(interval=0): 0.2s 发送 5861 帧（或 0.5s 8615 帧）
interval=10s: 3 周期墙钟 30s，tick 推进 3 分钟 → 6.00x
interval=90s → 0.67x
```

**影响**：误配可打爆 broker/CPU，多站点放大；模拟时间与墙钟不一致，`obs_time`/统计窗口对不上。

**改进**：库层 `interval >= 1s`（或 0.1s 下限 + 限速）；`advance` 按实际 elapsed 或注入虚拟时钟推导，不用 `int/60 or 1`；补 10s/90s/300s 测试。

#### F-30（Medium）`add_station` 允许不支持的 function_code/重复地址；0x34 产出结构错误帧

**位置**：`simulator/engine.py:116-138`；`simulator/engine.py:62-64`（固定 `build_timing_frame`）。

**证据/复现**：`add_station(..., function_code=0x34)` 后解码：

```text
func=0x34, elems=[('39',4.917),('38',12.56)], warnings=[]
```

0x34 小时报正文应为 F4/F5 数组，实际是定时报正文；接收方会按 34H 解析错误。CLI 只允许 30/32/33，但引擎 API 不校验；重复 `addr` 也不拒绝。

**改进**：引擎层复用 `_validate_function_code`（或按功能码路由到对应 body 构造器）；`add_station` 校验 interval/addr 唯一性；补 0x30/32/33 允许、0x34/35 拒绝测试。

#### F-31（Medium）水位加报双重边沿：连续越限丢报；比较量与上报量不是同一个数

**位置**：`simulator/engine.py:74-83`（引擎 `_alert_active` 门）、`simulator/water_level_station.py:21-29`（站内 `_last_report_level` 门）、`:31-37`（`generate_elements` 返回 `current+daily`，`check_alert_trigger` 只用 `current`）。

**证据/复现**：序列 5.00→5.20→5.40→5.00→5.00→5.30，阈值 0.05：

```text
实际加报 2 次（5.2、5.3），5.2→5.4 与 5.4→5.0 两次越限被吞
同一 tick 上报 0x39=5.233，而 check_alert_trigger 比较的 current=4.983（差 0.25m > 阈值）
```

**影响**：真实水位持续上涨/回落时只报第一次，后续越限全丢；加报阈值对上报值不成立，现场对不上。

**改进**：只保留一个边沿检测器（站内），以**上报的取整值**为基准，去掉引擎二次 `_alert_active`；`start` 时复位；`check_alert_trigger` 改纯函数或在帧生成前单点调用。

#### F-32（Medium）加报帧正文重复引导符；触发值与同帧要素值可不同

**位置**：`simulator/engine.py:85-91`（trigger 放最前 + 全部 elements）、`sl651/encoder.py:278-291`；`rain_station.py:34-35`、`water_level_station.py:37-38`。

**证据/复现**：雨量加报解码：

```text
[('20',1.0),('1F',0.0),('1A',1.0),('20',1.0),('26',1.0),('38',12.65)]
0x20 出现 2 次
```

水位站 `上报 0x39=5.000，加报触发值 5.0004`。

**影响**：同一帧两个相同引导符，接收方无法判断触发要素；触发值与要素值不一致，告警比对失真。

**改进**：trigger 与 elements 去重（若 trigger 已在 elements，用它替换该要素并置首，或从 elements 剔除）；trigger 用与要素相同的取整/编码值；补「0x33 中引导符唯一」测试。

#### F-33（Medium）雨量日/小时统计锚定进程启动时刻，不是自然日/整点

**位置**：`simulator/generators.py:62-75`（`last_day_tick/last_hour_tick` 从首次调用开始计）、`engine.py:100`。

**证据/复现**：启动 2026-03-01 23:50，1 tick=1min：

```text
日累计重置点：(1440,'03-02 23:50'), (2880,'03-03 23:50')
0x1A 小时雨量重置：00:50, 01:50 ...
```

**影响**：跨 00:00 的两个自然日被算进同一个「日降水量」；小时雨量不是整点桶；`obs_time` 与统计窗口矛盾。

**改进**：统计窗口由 `obs_time`/注入时钟决定；日界可配（0:00 或 8:00）；`advance` 跨日结算上一日；小时桶按整点对齐、跨界补 0。

#### F-34（Medium）TcpSender 断线状态机：假成功、半帧无重传、close 后重连、`reconnect` 名不副实

**位置**：`simulator/sender.py:128-164`。

**证据/复现**

- 对端 accept 后立即 RST：`send#1=True, send#2=True, accepted=1`。
- 服务端只收 20B 就断：`send#1=True`（对端半帧）。
- 8MB + timeout 0.3：`send=False`，对端收到 735044B（半帧）。
- `reconnect=False` 时 close 后 send 仍成功，`accept=2`；3 站点/4.5s 固定 1s/次 connect 失败，无退避。

**影响**：True 只代表写入内核缓冲；半帧污染接收端组帧；`reconnect=False` 也自动重连；共享锁下慢对端阻塞所有站点；无 keepalive/应用层确认，半开连接长期「成功」。

**改进**：明确 send 语义（入队 vs 对端收到）；失败关闭并整帧重传、记录半帧；`reconnect` 改名/加 `auto_reconnect`；指数退避 + 上限；SO_KEEPALIVE；共享发送器改队列。

#### F-35（Medium）发送返回 False 时站点无日志/计数/重试

**位置**：`simulator/engine.py:66-72`（只有 `if ok` 才 log）、`:93-98`（加报同样）。

**证据/复现**：Sender 恒返回 False，3 周期：

```text
send 调用次数: 3 | 站点日志行数: 1（仅「启动」）
```

**影响**：TCP 断开、MQTT 鉴权失败等持续失败时日志无异常（TcpSender 仅一条 warning/次）；无失败计数，运维无法判断站点是否在发。

**改进**：失败记 WARNING（原因/次数），累计 `sent_ok/sent_fail` 并暴露状态；按失败类型重试/退避；加报失败升级 ERROR。

#### F-36（Medium）`--config` 与单站参数优先级静默、空 stations 永久空转、未知键静默忽略、YAML 编码未指定

**位置**：`tools/simulate_cli.py:174-175`（`if args.config: return _load_config(...)` 忽略其他参数）、`:268-319`（空 stations/未知键）、`:233-241`（`open(config_path)` 默认编码）。

**证据/复现**

- `--config conf.yaml --proto sl651 --target 127.0.0.1:9 --addr FFFFFFFFFF` 实际仍走 MQTT（配置内 broker），CLI 参数被静默忽略。
- `stations: []` → 「已启动，共 0 个站点」永久空转。
- `intreval:1 / enable_alart:true` 静默用 300s、加报关闭，无 warning。
- GBK 中文注释配置 → 未捕获 `UnicodeDecodeError` 栈退出（rc=1）。

**改进**：合并配置与 CLI 后打印实际生效值并警告被忽略项；stations 为空报错退出；未知键/未知类型报错；`open(..., encoding="utf-8-sig")` 并捕获 `UnicodeDecodeError`。

#### F-37（Low）墒情站生成/上报不一致：6 层只报 4 层、温度序列丢弃、`add_rain` 从未调用

**位置**：`simulator/soil_station.py:20-27`、`simulator/generators.py:113-146`。

**证据**：报文字段 `0x10~0x13/0x38`，生成器 6 层 + 6 温度；`add_rain` 调用点仅在定义处。**影响**：墒情不随降雨变化；温度状态白算；类型映射两处维护。**改进**：上报 6 层 + 温度或删多余状态；接上 `add_rain`；`STATION_TYPE_MAP` 与站类常量单一来源。

#### F-38（Low）`--proto {mqtt,sl651}` 把传输层与协议层并列，`--proto sl651` 实为 TCP

**位置**：`tools/simulate_cli.py:138-139,190-200`、`tools/README.md`。

**影响**：新用户以为 mqtt 模式不是 SL651，或以为 sl651 模式支持串口/其他链路。**改进**：改名 `--transport {mqtt,tcp}`，保留 `--proto` 别名并 deprecate。

#### F-39（Low）`decode_cli` JSON/文本脱敏与 `--show-raw` 语义不一致、退出码复用 2

**位置**：`tools/decode_cli.py:143-154,179-180,236-258`。

**证据**：`-o json --show-raw` 仍输出 `station_addr:"00********"`、`center_addr:"**"`；文本 `--show-raw` 原始报文行有全帧，但地址行仍遮蔽。`sl651 --hex`（用法错误）与 `sl651 --hex "ZZ"`（报文错）都 rc=2。**影响**：JSON 消费者拿不到站址主键；CI 无法区分调用错误/报文错误。**改进**：`--show-raw` 时 JSON 输出未脱敏字段（或加 `--no-mask`），文本两处一致；用法错 2、全失败 3、部分失败 4。

### 3.4 Web

#### F-40（Medium）Web 无输入上限/前端无超时，大报文导致数秒阻塞与数百 MB RSS

**位置**：`web/app.py:519-527`（无 `MAX_CONTENT_LENGTH`）、`:309`（`cleanHex` 无长度上限）、`:396-421`（`busy=true`，无 AbortController/timeout）；`sl651/decoder.py:980`（`_build_byte_map` 按整个输入生成）、`:1010`（`frame_length` 用输入总长）。

**证据**：1MB 合法前缀 + 尾随数据 → 0.437s、5.0MB byte_map；16MB 合法前缀 → 4.66s、RSS 243.6MB。前端 `fetch` 无超时，后端慢/死循环时按钮永久 disabled。

**影响**：本机工具在共享网络/大报文下是内存与 CPU DoS 面；用户无法取消。**改进**：`MAX_CONTENT_LENGTH`（如 128KB hex）、输入长度校验、前端 AbortController + 10s 超时、后端限时/限内存；`decode()` 严格尾随或按实际帧长计算 byte_map。

#### F-41（Low，沿用）CLI/Web 不走 `feed()`，SYN/DIV 多包无法在界面/批量模式重组

**位置**：`tools/decode_cli.py:226-229`、`web/app.py:492-499`。v2.7 L-3 已记录，仍未闭环；当前 `decode()` 对多包会 warning/空要素，但不会重组。**影响**：真实抓包中的多包帧只能写 Python 脚本处理。**改进**：CLI 加 `--stream/--feed`；Web 加「按流解析」模式，展示 `reassembled/packet_count`。

---

## 四、安全与隐私

| 编号 | 级别 | 问题 | 证据 | 改进 |
|------|------|------|------|------|
| S-1 | **High** | `to_dict()`/`elements` 明文输出密码：SL651 顶层 `password`、49H 旧/新密码、40H/42H 参数 03 密码、SL427 96H 修改密码响应、SL427 下行 raw 摘要 | `sl651/decoder.py:78,1108-1165`；`sl427/decoder.py:1051-1053`；CLI `_sanitize_dict` 只处理顶层；Web 只遮顶层；实测 49H Web/CLI 均显示 `旧密码 0x1111 / 新密码 0xABCD` | 在 `common/redact.py` 按 `ElementDef.sensitive` 统一脱敏；`to_dict(redact=True)` 默认；CLI/Web 共用；`--show-secrets` 才显示 |
| S-2 | Medium | Web 返回完整中心站/遥测站地址，CLI 已脱敏 | `web/app.py:442-447`；CLI `_mask_*`；同一 SL651 样例 Web `00418D2337` vs CLI `00********` | 抽共享 `mask_addr`；Web 默认遮蔽；测试断言地址以 `*` 结尾 |
| S-3 | **High** | MQTT 口令、SL651 整帧（含密码/站址/观测值）进入 argv；同机 `ps`/`/proc`/CI 日志可读 | `simulator/sender.py:67-76`；实测 argv 含 `-P S3cr3t!` 与 `-m 7E7E...04D2...`；`sl651/encoder.py:184-185` 密码在帧头 | 改 paho/0600 配置文件/环境变量/stdin；避免 `-m` 传整帧；日志不打印 cmd；必须用 mqttx 时至少不要让非零 SL651 密码进 argv |
| S-4 | Medium | 只给 password 不给 username 时 `-P` 根本不传，假认证 | `simulator/sender.py:75-76` | password 存在即传 `-P`（username 空则显式 `-u ""` 或报错）；启动做一次 CONNACK 鉴权自检 |
| S-5 | Medium | 无 TLS/mTLS；示例匿名 broker + `password: 0` | `simulator/sender.py` 全篇无 ssl；`examples/stations.yaml:3-5` | 加 `--tls/--cafile/--cert/--key`；示例用占位符；`password==0` 打 WARNING |
| S-6 | Low | Web 无 CSP/安全头、错误 `str(e)` 外发、无服务端日志 | `web/app.py:519-522` | 注册统一 JSON errorhandler + `logger.exception`；加 CSP/XCTO；错误码映射，不外发原始异常 |

> 说明：Web 当前绑定 `127.0.0.1`、`debug=False`，CORS/CSRF/无鉴权在本地工具威胁模型下可接受；S-1~S-6 是「截图/日志/共享部署」场景的风险。XSS 已实测不可利用（`esc()` 覆盖文本节点），不计入。

---

## 五、测试与工程化缺陷

#### T-01（High）测试假绿：数值/符号/旧方言/54H/下行均可被破坏而通过

**证据**

- `tests/test_round1_blindspots.py:151-164` 充值量测试只断 `crc_ok`、只打印字节，没有金额断言；变异「`build_set_recharge` 忽略金额、恒发 0」→ PASSED。
- `tests/test_sl651.py:173-192` 有符号水位只断言 `len(wl)>0`，不断言 `-0.345`；变异「`_parse_signed_bcd` 去掉负号」→ PASSED。
- `tests/test_sl651_multipacket.py:209-223` 旧方言只断言 `len(out)==1 and crc_ok`，不断言 elements；F-02 空要素可通过。
- `tests/test_sl427_query_afn.py:89-95` 54H 注释/断言按错误表（bit0 确认/bit2 水位），F-11 错表可通过。
- `tests/test_sl651.py:213-231` SL427 下行只断言 `len(elements)>=1`，摘要即可通过 F-23。
- `tests/test_sl651.py:1002-1019` 均匀报只覆盖 0x39 正数 28.96，不覆盖 0x38 电压/负数；F-01 可通过。
- `tests/test_simulator_integration.py:46` 直接替换 `runner._stop.wait`、`interval=0`，不验证真实调度/F-26/F-27/F-31。

**影响**：这些测试给出「数值级验证」「下行解码」「旧方言兼容」的假象；CI 绿不代表行为正确，是历史多轮漏报的直接原因。

**改进**：对关键字段做数值/字节级断言；统一 `_expect_exception` 只接受指定异常；把 54H/下行测试先改红；引入 mutation testing（金额、符号、均匀组、FFxx）；测试必须验证「错误的实现会失败」。

#### T-02（Medium）12 个手工脚本 + 硬编码 `run_all`，无自动发现/覆盖率

- `tests/run_all.py:17-30` 手写 12 条；新增 `test_*.py` 不会被运行；删除测试函数不会触发计数断言。
- `pytest` 可收集 **185 项**（实测 4.17s），但 CI 只用 `run_all`；无 `conftest.py`/fixture/parametrize；11 个套件复制 `FAILURES/main`。
- 无 coverage 门禁；README 的 61/10/13/21 计数手工维护，已多次漂移。

**改进**：pytest + conftest；`run_all` 薄封装；CI 输出 JUnit/coverage 并断言收集数；测试分层 `core_sl651/core_sl427/integration/cli_web`。

#### T-03（Medium）CI 门禁不足：无 lint/type/coverage/timeout，依赖未锁，矩阵未覆盖 3.13/3.14

- `.github/workflows/ci.yml:25-30` 只跑测试；无 `ruff/mypy/coverage/compileall/timeout-minutes/permissions/cache`；`flask` 未锁；`requirements.txt` 核心与可选混装。
- 本地 3.14.2 通过，但 CI 只 3.10~3.12；无 wheel 构建/安装冒烟。

**改进**：加 lint/type/coverage job、`timeout-minutes: 10`、`permissions: contents: read`、pip cache；锁 Flask 上界或加 lockfile；矩阵加 3.13（3.14 可先 `continue-on-error`）；`python -m build` + wheel 安装冒烟。

#### T-04（High，工程化）无打包元数据，19 处 `sys.path.insert`，核心与 Web 依赖未分层

- 无 `pyproject.toml/setup.py/setup.cfg`；`sl651`/`sl427` 核心零依赖，但 `requirements.txt` 无条件装 Flask；版本只在 `sl651/__init__.py`。
- 影响：不能 `pip install`；部署/CI 依赖 cwd hack；无 console_scripts；SL427 不能独立安装（见 A-1）。

**改进**：`pyproject.toml` + `src/` + extras `[yaml]/[web]` + `console_scripts`；`requires-python`；移除 path hack；单版本源。

#### T-05（Medium）变异测试只证明「不抛异常」，不证明「不挂起」；无大输入/性能测试

- `tests/test_fuzz_decoders.py:80-112` 只 `except ALLOWED`；无 signal/子进程超时；CI 无 timeout。
- 无 `feed()` 100k 帧、10MB 尾随、Web 16MB、DIV 5000 warnings 等回归；A-3/F-24/F-40 均可在 CI 外复发。

**改进**：变异体限时执行（100ms/帧）；CI timeout；补性能/大输入回归；记录「实际进入解析路径」的帧数。

#### T-06（Medium）测试直接依赖 32 处私有符号/私有状态

- 测试导入 `_parse_comprehensive`、`_parse_signed_bcd`、`_fmt_time_427`、`_format_addr`、`_lookup_ascii`、`_make_def_byte`、`runner._run()`/`_stop.wait`、`dec._pending` 等；重构解码器/模拟器时测试先坏，且可能绕过公共入口（如 `_parse_comprehensive` 不经 CRC/帧解码）。

**改进**：把需要测试的格式化/地址/时间函数提升为公共工具；测试只走公共 API；需要内部覆盖时用专门 `tests/internal/` + 明确契约。

#### T-07（Low）测试/文档计数手工维护，README 与实现已漂移

- 根 README 10 套件 vs 实际 12；`test_sl651.py` 内含 SL427/simulator/Web 测试，失败被记到「SL651 主套件」；`web` 403 行 HTML/JS 0 测试；MQTT `send()`、`simulate_cli.main`、`decode_cli --file` 未测。
- **改进**：按协议/层拆分；用 `run_all.SUITES` 生成 README 计数；补 Web/CLI/MQTT 测试。

---

## 六、文档/合规缺陷

| 编号 | 级别 | 问题 | 证据 | 改进 |
|------|------|------|------|------|
| D-1 | Low | 根 README 仍写「10 套件」，且「跑全部测试」命令只跑主套件 | `README.md:16,31-32`；实际 `run_all.py` 12 套件、185 pytest | 改 12 套件/`run_all.py`；CI 校验计数 |
| D-2 | High | 能力矩阵与实现矛盾：SL427 A0/A1/A2 解码 ✅、FFxx ✅；README「上行/下行全功能编解码」 | `docs/project.md:228-230,239,584`；`sl427/decoder.py:1563-1572`；`README.md:5` | 矩阵由注册表生成；下行未实现改「—」+ issue；FFxx 明确「仅解析数据域，不支持子功能」直到修复 |
| D-3 | Medium | `project.md` 写「正文长度不匹配 → DecodeError」，SL651 `decode()` 实际宽容尾随 | `docs/project.md:153` vs A-3 | 文档明确 `decode` 宽容/`strict` 选项，或实现严格模式 |
| D-4 | Low | LICENSE 仍是 Apache 模板占位符，无 NOTICE，第三方参考边界不清 | `LICENSE:189`；README 致谢 njnrs | 补版权人/年份、NOTICE；说明参考范围/许可 |
| D-5 | Low | 无架构文档/ADR；版本只在 sl651；无 `SPEC_VERSION`/edition | `sl651/__init__.py:46`；`sl427` 无版本；docs 以 requirements/test/roadmap 混合 | 增加 `docs/architecture.md`/ADR；版本单一来源；结果带协议/规约版本 |

---

## 七、历史审计对照（新增性说明）

| 本轮项 | 历史状态 | 说明 |
|--------|----------|------|
| F-01 均匀报电压/负数损坏 | v2.2 C-1 修了「多组数据」但只测 0x39 正数 | **新发现**（同函数的新分支） |
| F-02 旧方言正文空要素 | v2.5 L-2 修了 `feed()` 提取，测试只断 len/crc | **残余/新证据** |
| F-03 0 字节定义符截断 | 未见历史 | **新发现** |
| F-04 SL651 非法时间 | v1.2.6 B1 只修 SL427 | **新发现（SL651 侧）** |
| F-05 容器形状泄漏 | v2.5/v2.6 修了值级校验，未覆盖元组形状 | **残余/新证据** |
| F-10 FFxx 子功能 | v2.1 只修 FF 尾部 Tp 剥离 | **新发现** |
| F-11 54H 错表 | 未见历史；测试锁定错误 | **新发现** |
| F-12 填充误吞 BIN | v1.3.2「填充全分支」过度外推 | **新发现（反向缺陷）** |
| F-13 DIV 混组 | 历史已承认「无报文 ID」风险，但判据仍发布有效数据 | **架构风险升级** |
| F-14 水质顺序 | v3.0 修解码小数位，未修编码顺序 | **新发现** |
| F-15 DIV 地址 ValueError | v2.8 M-2 只保护数据域 | **新发现（同类外推）** |
| F-16 SL427 feed 半帧 | v2.5 L-2 只针对 SL651 | **新发现** |
| F-17/F-18 静默截断 | v2.9 L-1 只修 B1/查询响应一部分 | **残余/外推** |
| F-19 时间校验 | v1.2.6 B1 只修 `_fmt_time_427` 半字节；63H/Tp 未统一 | **残余** |
| F-23 下行 0 覆盖 | v1.9 L-11/v2.x P4 已知，但矩阵仍标 ✅ | **文档真实性新证据** |
| F-25 mqttx rc=0 | 未见历史 | **新发现（Critical）** |
| F-26 雨量按调用 | 未见历史 | **新发现** |
| F-27 引擎 start 不可停 | v2.1 L15 只补 join | **新发现** |
| F-28 发送器致命错误空转 | v1.8 修了 add_station 崩溃 | **新发现** |
| S-1 49H 要素泄密 | v2.1 M14 只遮顶层密码；v2.5 L-7/v2.6 L-4 只遮 raw/error | **新发现（elements 层）** |
| S-3 argv 整帧 | 历史只提示 MQTT 密码可能在进程列表 | **新发现（整帧/ SL651 密码）** |
| T-01 测试假绿 | 历史多次提「伪测试/弱断言」，本轮给出可复现变异 | **系统性证据** |
| 尾随宽容/CLI 无 feed | v2.1 R3/v2.7 L-3 明确保留 | **沿用，不冒充新缺陷** |
| AUX 死常量/无打包 | AUX 死常量历史已知；无包元数据未系统审计 | **沿用 + 新架构证据** |

---

## 八、改进路线图（按投入产出排序）

### P0（先止血，1~2 天）

1. **F-25 mqttx 成功语义**：解析 stderr/换 paho；broker 不可达时 `send()` 返回 False 且不打印「已发送」；加失败计数/退避。
2. **F-27/F-28 引擎生命周期**：`_running` Event、`stop()` 让 `start()` 退出、拒绝二次 start、运行中 add/remove、SIGTERM；站点致命错误上报引擎并让 CLI 非零退出。
3. **S-1/S-2/S-3 秘密边界**：`common/redact.py` + `ElementDef.sensitive`；`to_dict(redact=True)` 默认；CLI/Web 共用；Web 地址遮蔽；MQTT 凭据移出 argv。
4. **F-01/F-10/F-11/F-12**：均匀报无条件消费重复组 + 负数；FFxx 消费子功能；54H 改用 `RT_KINDS_QUERY`；BIN 字段不再套 AA/FF fill。四项都是「小改动、大正确性」。
5. **T-01 测试先红**：把充值量、符号、旧方言、54H、下行、均匀电压的测试改成数值级断言；修复前先让它们失败。

### P1（1~2 周）

6. **A-1/A-2/A-4 共享模型与分层**：`common/` + `model/issue` + `framing/parse/view`；`to_dict` 原始类型；`Issue` 结构化；`FrameCodec`/`StreamSession`。
7. **SL427 数据完整性**：F-13 歧义标记、F-15 受控边界、F-16 半帧保留、F-17/F-18 consumed 对账、F-19 统一时间校验、F-23 下行解码或矩阵改「—」。
8. **模拟器可信度**：F-26 elapsed 累计、F-29 时间模型/限速、F-31/F-32 加报单点/去重、F-33 自然日/整点、F-34/F-35 发送语义与健康状态、YAML schema/编码。
9. **工程化**：`pyproject.toml` + `src/` + extras/console_scripts；pytest/conftest/coverage/ruff/mypy；CI timeout/3.13/wheel；测试分层。
10. **Web**：`MAX_CONTENT_LENGTH` + 前端 AbortController/超时；拆模板/static；CSP；统一 errorhandler。

### P2（随版本）

11. **A-5/A-9**：单一 `ELEMENT_DEFS`/AFN registry；能力矩阵由注册表生成；`SPEC_VERSION`/schema version；文档计数自动校验。
12. **性能**：`bytearray + offset` 缓冲、CRC 查表、input cap；`decode()` 严格/宽容显式化；大输入/100k 帧回归。
13. **文档/合规**：根 README 12 套件、`build_query_body` 正文说明、LICENSE/NOTICE、架构文档；`--show-raw`/退出码/`--proto` 命名收敛。
14. **能力补全**：SL651 SYN/ASCII 下行编码；SL427 下行解码；SL427 全 AFN registry；模拟器 SL427 adapter。

---

## 九、附录：关键复现命令

> 所有命令在 `sl651-toolkit/` 下执行；不修改仓库文件。部分脚本为最小化内联。

### A. mqttx 假成功

```bash
mqttx pub -t t -h 127.0.0.1 -p 1 -m hi -q 0; echo rc=$?
# → 打印 Error: connect ECONNREFUSED，但 rc=0

python3 - <<'PY'
from simulator import MqttxSender
print(MqttxSender("127.0.0.1", 1, timeout=5).send("7E7E00", "0000000001"))
PY
# → True
```

### B. 0x31 均匀报电压损坏

```python
from datetime import datetime
from sl651 import SL651Encoder, SL651Decoder
from sl651.bcd import datetime_to_bcd
from sl651.encoder import _encode_bcd
enc = SL651Encoder(center_addr=1, station_addr="1234567890", password=0, station_type=0x4B)
body = bytearray([0xF1,0xF1]) + bytes.fromhex("1234567890") + bytes([0x4B])
body += bytes([0xF0,0xF0]) + datetime_to_bcd(datetime(2024,1,1))[:5]
body += bytes([0x38,0x12])          # 电池电压 2B/2 位小数
for i in range(12):
    body += _encode_bcd(12.0 + i, 2, 2)
r = SL651Decoder().decode(enc.build_frame(0x31, bytes(body)))
print(r.crc_ok, len(r.elements), [(e.code, e.value) for e in r.elements], r.warnings)
# → True 1 [('38', 12.0)] []
```

### C. 旧方言 0101 空要素

```python
from sl651 import SL651Encoder, SL651Decoder
enc = SL651Encoder(center_addr=1, station_addr="1234567890", station_type=0x48)
body = enc.build_timing_body([(0x39, 12.345, 4, 3)])
r = SL651Decoder().decode(enc.build_frame(0x32, body, ascii_mode=True))
print(r.encoding, r.crc_ok, r.elements, r.warnings)
# → ASCII True [] []
```

### D. 引擎 stop 不停 / 雨量 5 倍

```python
import threading, time
from simulator.engine import SimulatorEngine
from simulator.sender import Sender
from simulator import WaterLevelStation
class S(Sender):
    def send(self, *a): return True
    def close(self): pass
eng = SimulatorEngine(S())
eng.add_station(WaterLevelStation("1234567890"), interval=0.2)
t = threading.Thread(target=eng.start, daemon=True); t.start()
time.sleep(0.5); eng.stop(); time.sleep(0.3)
print("start alive after stop:", t.is_alive())   # True
```

```python
from simulator.generators import RainGenerator
g = RainGenerator(raining=True, rain_intensity=1.0, rain_remaining_minutes=1000)
for tick in (0, 5, 10, 15):
    g.next(tick)
print(g.daily_accum)   # ≈4.03，而不是 15
```

### E. SL427 FFxx / 54H / 填充 / 水质顺序

```python
from sl427 import SL427Encoder, SL427Decoder, encode_address, make_ctrl, encode_tp
from datetime import datetime
enc = SL427Encoder(encode_address()); dec = SL427Decoder()
# FFxx：FF + 子功能 01 + 水位 4B + Tp
f = enc.build_frame(0xFF, make_ctrl(1, 0x02), b"\x01" + bytes.fromhex("45230100"),
                    tp=encode_tp(datetime(2026,1,1)))
print([(e.name, e.value) for e in dec.decode(f).elements])
# → 水位 1234.501（应为 12.345）

# 54H：mask 0x0005 = 表23 的雨量+流量
f = enc.build_frame(0x54, make_ctrl(1, 0), bytes.fromhex("0500"))
print([(e.name, e.value) for e in dec.decode(f).elements])
# → 确认/应答、水位（错）

# 60H：0xAA = 170s 合法
f = enc.build_frame(0x60, make_ctrl(1, 0), b"\xAA")
print([(e.name, e.value) for e in dec.decode(f).elements])
# → '-'

# 水质乱序
from sl427.decoder import _parse_water_quality_427
data = bytes([0x03,0,0,0,0]) + bytes.fromhex("89670000") + bytes.fromhex("45230100")
print([(e.name, e.value) for e in _parse_water_quality_427(data)])
# → 水温 678.9 / pH 123.45（应为水温 1234.5 / pH 67.89）
```

### F. 49H 密码要素泄漏

```bash
python3 tools/decode_cli.py sl651 --hex \
"7E7E1234567890011111498010020000261201204209031011110310ABCD05346A"
# → 要素表：旧密码 0x1111 / 新密码 0xABCD（顶层「密码」已遮）
```

### G. feed O(N²)

```python
import time
from datetime import datetime
from sl651 import SL651Encoder, SL651Decoder
enc = SL651Encoder(station_addr="1234567890")
f = enc.build_timing_frame([(0x39, 1, 4, 3)], datetime(2024, 1, 1))
for n in (50000, 100000):
    d = SL651Decoder(); t = time.time(); d.feed(f * n)
    print(n, round(time.time() - t, 2))
# → 8.21 / 29.16（约 4.4MB）
```

---

## 十、审计声明

- 本报告只读审计，未修改任何源码、测试、配置或既有文档；新增文件仅本报告。
- 历史 v1.1~v3.1 已闭环的规约条文问题（CRC/字节序/表 C.1/表 33~44/地址法/FF 尾 Tp 等）未重复列举；本报告聚焦架构、运行时与测试盲区。
- 所有标「实测」的结论均在 Python 3.14.2 下复现；mqttx 为 `/Users/wainshine/.local/bin/mqttx`。不同环境（MQTT 版本、Python 3.10~3.12）下个别行为可能不同，但代码路径一致。
- 建议下一轮审计以本报告的 P0 修复为输入，重点复核：mqttx 成功语义、引擎生命周期、0x31 均匀报、SL427 FFxx/54H/fill、密码脱敏、测试断言强度。
