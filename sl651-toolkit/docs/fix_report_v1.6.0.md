# SL651-Toolkit v1.6.0 修复报告

> 修复基线：`ef6ec39`（tag `v1.5.1`，Gen3 自审计 v3.2 与 W1 规范化整改之前）→ 修复前 HEAD `0e78305`（W1 整改完成）
> 修复轮次：Batch 1（三代代码审计复核后「确定的问题」）
> 复核/去重依据：`audit/audit_review_v3.3.md`（对《代码审计 3 代全量报告》的逐条复核与抗辩）
> 修复后验证：`bash scripts/check.sh` → 12/12 套件通过；`python3 -m pytest -q tests` → **202 passed**（修复前 185）；福建/北京真实语料要素级基线不变
> 版本：`1.6.0`（`VERSION` 与 `sl651/__init__.py` 同批更新；**未打 tag、未发版**，发版仍由业主签字）

## 1. 修复清单（已闭环）

| # | 问题 | 来源 | 修复文件 | 回归测试 |
|---|---|---|---|---|
| 1 | SL427 设置时钟 10~12 月按 BIN 写入月号（编出 `0xAA/0xAB/0xAC`，BCD 非法） | 三代 P0-1（新） | `sl427/encoder.py` | `test_sl427_clock_week_month_spec` |
| 2 | SL427 `AFN=51H` 时钟未剥星期高位 → 所有带星期时钟报“无效时间”；切换记录 10~12 月月号错（16~18 月） | 三代 P0-1（新） | `sl427/decoder.py` | 同上 + `test_sl427_switch_record_month_spec` |
| 3 | SL427 水质参数编码未按位号升序、未拒绝重复 bit → 解码张冠李戴 | v3.2 F-14（三代误标“新发现”） | `sl427/encoder.py` | `test_sl427_water_quality_order_spec` |
| 4 | SL427 `_parse_signed_bcd` 将非法符号半字节 1H~EH 静默清零（`00000050`→`0.000`） | 三代 P0-3（新） | `sl427/decoder.py` | `test_sl427_signed_bcd_sign_spec` |
| 5 | SL427 `AFN=54H` 误用 `CTRL_FUNC_MAP`，16 位图整体错位 | v3.2 F-11 | `sl427/decoder.py` | `test_sl427_bin_fields_not_fill_spec`、`test_sl427_query_afn.py::test_54h_*` |
| 6 | SL427 `AFN=FFxx` 未消费第 2 字节子功能码 → 数据域整体错位 | v3.2 F-10 | `sl427/decoder.py` | `test_sl427_ff_sub_afn_spec` |
| 7 | `_is_fill` 误套用到 BIN 位图/计数/码长（60H 170s/255s、5DH 计数、53/54/A0/A1 位图） | v3.2 F-12 | `sl427/decoder.py` | `test_sl427_bin_fields_not_fill_spec` |
| 8 | SL651 `0x31` 均匀报丢组/错位、第 2 组起负数失效、无告警 | v3.2 F-01 | `sl651/decoder.py` | `test_sl651_uniform_groups_spec` |
| 9 | SL651 45H 缺测填充时仍告警“保留位非零”自相矛盾 | 三代 P0-5（部分） | `sl651/decoder.py` | `test_sl651_45h_fill_no_reserved_warning_spec` |
| 10 | `SL651Encoder` 站点地址接受空格/分隔符 → 4B 畸形帧头 | 三代 P1（新） | `sl651/encoder.py` | `test_sl651_encoder_station_addr_spec` |
| 11 | BCD 工具边界：`bcd_to_int` 截断、`int_to_bcd_bytes(…,0)` 空串、微负数编负零 | 三代 P2（新） | `sl651/bcd.py`、`sl651/encoder.py` | `test_bcd_bounds_spec`、`test_negative_zero_spec` |
| 12 | `mqttx` 连接失败仍 rc=0 → 模拟器“假成功” | v3.2 F-25（Critical） | `simulator/sender.py` | `test_protocol_contracts.py::test_mqttx_false_success` |
| 13 | 引擎 `start()` 不可停、重复 start 双发、站点 `SendError` 不上报、interval 无校验 | v3.2 F-27/F-28、三代 P1（NaN） | `simulator/engine.py`、`tools/simulate_cli.py` | `test_engine_lifecycle`、`test_interval_validation` |
| 14 | `RainGenerator` 干期幽灵降雨（结束后强度不归零、晴天持续累计）+ 300s 间隔按 1 分钟累计 | 三代 P0-2（新）+ v3.2 F-26 | `simulator/generators.py`、`rain_station.py`、`base_station.py`、`engine.py` | `test_rain_ghost_and_time_step` |
| 15 | CLI/Web 脱敏分叉：Web 明文站址、CLI/Web 均明文 elements 密码/地址类要素 | v3.2 S-1/S-2、CONTRACTS INV-8 | `sl651/redact.py`（新）、`tools/decode_cli.py`、`web/app.py` | `test_web_api`、`test_cli_json_masking`、`test_redact_shared_module` |
| 16 | `decode_cli`：SL651 单位重复打印、CRC 失败退 0、错误写 stdout | 三代 P2（新） | `tools/decode_cli.py` | `test_cli_crc_exit_code` |
| 17 | 6 处测试假绿（54H 错表、充值量/负水位无数值断言、旧方言只看 CRC、FAILURES 在 pytest 下不抛错） | v3.2 T-01、三代 §3.3 | `tests/test_sl651.py`、`test_sl427_query_afn.py`、`test_round1_blindspots.py`、`test_sl651_multipacket.py`、`test_fuzz_decoders.py` | `pytest -q tests` → 202 passed |

## 2. 未修复 / 明确排期（不冒充闭环）

- v3.2 `F-13` DIV 重组歧义、`F-23` SL427 下行解码能力、`F-31/F-32` 加报单点、`F-34/F-35` TcpSender/失败统计、`F-36` YAML schema、`F-40` Web 输入上限、`F-41` CLI/Web `feed()`；`F-02` 旧方言正文解析、`F-03/F-05` 家族（40H/42H A 开头 HEX、`f_len==0` 静默截断）；
- 架构项 `A-1`（共享模型/分层）、`A-3/F-24`（缓冲与告警上限）、`T-04`（打包/pyproject）；
- 三代报告中「证据不足/未复现」4 条（ASCII 下行地址、`_find_valid_start` 误杀大帧、53H/A1H 变长标签、`innerHTML` 转义）保留待复核，不纳入本轮修复。

## 3. 验证证据（2026-12-02 实测）

```bash
$ bash scripts/check.sh
结果: 12/12 个套件全部通过          # exit 0

$ cd sl651-toolkit && python3 -m pytest -q tests
202 passed in 5.29s

# 时钟（表12）：12 月编码 D5 = 0x72（星期五 5<<5 | BCD 0x12），解码可读星期
$ python3 -c "...build_set_clock(datetime(2026,12,2,10,20,30))..."
681668001100000100113020100272260000453001021226007c16

# AFN=51H：合规 0xA5（星期五/5 月）→ "2026-05-02 10:20:30 周五"
# FFxx：sub=01 + 水位 4B → 水位 12.345（修复前 1234.501）
# 54H/A0H 同 mask 0x0005 → "雨量、流量(水量)"（修复前 54H 为"确认/应答、水位"）
# 60H 0xAA → 170；5DH 0xAAAA → 43690（修复前均为 "-"）
# 水质乱序 [(1,700),(0,250)] → 水温 25.0 / pH 7.00（修复前 70.0 / 2.50）
# 0x31 12 组电压/12 组负数 → 12/12 正确（修复前 1 组 / 9 个 "-"）
# CLI 49H 文本/JSON：旧密码/新密码 → ****（修复前 0x1111/0xABCD）
# mqttx 不可达：send() → False（修复前 True）；引擎 stop() 后 start 线程退出（修复前常驻）
```

## 4. 行为变更（兼容性说明）

- **更严格校验**（非法输入由静默变报错，属修复）：`SL651Encoder(station_addr)` 仅接受 10 位纯 HEX；`SL427Encoder.build_set_water_quality` 拒绝重复 bit；`SimulatorEngine.add_station` 拒绝 NaN/inf/≤0 的 interval；`bcd_to_int` 拒绝 >1 字节入参；`int_to_bcd_bytes` 拒绝 0 字节长度。
- **CLI/Web 输出变更**（预期）：默认脱敏范围扩大到 elements（密码/地址/信道类显示 `****`）；CRC 失败退出码 2；CLI 文本单位不再重复；错误信息改走 stderr。
- **解码语义修正**（预期）：54H 种类名、FFxx 水位值、0x31 多组值、BIN 字段不再显示 `-`；旧实现下依赖这些错误输出的调用方需同步。
- **引擎 API**：`SimulatorEngine.start()` 现在阻塞直到 `stop()`/致命错误；重复 `start()` 抛 `RuntimeError`；站点 `SendError` 会从 `start()` 抛出（CLI 捕获后非零退出）。
- 合法报文的正常解码行为、福建/北京语料要素级基线与既有测试口径保持不变。

## 5. 与历史报告的关系

- 本报告不修改任何历史审计报告：`audit_report_v3.2.md`、`audit_review_v3.3.md` 均原样保留；
- 三代报告中 21 条与 v3.2 重复的条目未重复计费（去重见 `audit_review_v3.3.md` 第 2 节）；
- Gen3 `known_gaps` 更新见仓库根 `HANDOVER.md`。
