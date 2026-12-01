# SL651-Toolkit v1.7.0 修复报告（Batch 2）

> 修复基线：`2abee08`（v1.6.0 Batch 1 完成）
> 修复范围：v3.2 `F-13`（分帧重组歧义）、`F-23`（SL427 下行帧解码）、`F-21`（重组 CRC 语义）
> 复核/排期依据：`audit/audit_report_v3.2.md` §八 P1、`audit/audit_review_v3.3.md` §3
> 修复后验证：`bash scripts/check.sh` → 12/12 套件通过；`python3 -m pytest -q tests` → **206 passed**（Batch 1 后 202，+4）
> 版本：`1.7.0`（`VERSION` 与 `sl651/__init__.py` 同批；**未打 tag、未发版**）

## 1. 修复清单（已闭环）

| # | 问题 | 修复内容 | 文件 | 回归测试 |
|---|---|---|---|---|
| 1 | v3.2 F-13：陈旧高分片 + 新末片可拼成 `crc_ok=True` 的错误报文（协议无报文标识） | 新增重组歧义判定：记录各分片到达时刻，分片到达间隔 > `reassembly_gap_s`（默认 2s）或组内跨度 > `reassembly_span_s`（默认 30s）判为歧义；歧义组 `crc_ok=False` + `reassembly_ambiguous=True` + 告警；`strict_reassembly=True` 时直接丢弃并写 `errors`；构造器新增三个可选参数 | `sl427/decoder.py` | `test_sl427_multiframe.py::test_reassembly_ambiguity_marked`、`test_strict_reassembly_drops_ambiguous` |
| 2 | v3.2 F-23：SL427 下行帧只有「下行报文」摘要，命令数据域不可审计 | 新增下行 D 域解析：参数设置 10H/11H/12H/15H/16H/17H/18H/19H·1AH/1BH/1CH/1DH/1EH/1FH/20H、控制 90H~96H、配置 A0H~A2H、查询 50H~65H（含 61H 图片编号）、链路检测 02H；按附录 B 族剥离 AUX= PW(2B)+Tp(7B) 并回显（密码类要素进入统一脱敏） | `sl427/decoder.py`、`tools/decode_cli.py`、`web/app.py` | `test_spec_conformance.py::test_sl427_downlink_decode_spec`、`test_sl651.py::test_sl427_downlink`、`test_protocol_contracts.py::test_sl427_downlink_redaction_and_display` |
| 3 | v3.2 F-21：重组报文 `crc_calc/crc_recv=0` 且 `crc_ok=True`，展示层显示“CRC 0/0 通过”误导 | `DecodedMessage` 新增 `crc_scope`（`frame`/`fragment`）；重组消息标注为分片逐片校验，CLI/Web 显示「分片逐片通过 / 歧义不可信」；`to_dict()` 同步新增键 | `sl427/decoder.py`、`tools/decode_cli.py`、`web/app.py` | 同 1/2 的展示断言 |

## 2. 行为变更（兼容性说明）

- **默认策略**：歧义重组仍输出消息（便于人工研判），但 `crc_ok=False` + `reassembly_ambiguous=True`；需要“宁可少给不可错给”的网关应使用 `SL427Decoder(strict_reassembly=True)`。
- **`crc_ok` 语义收窄**：重组消息的 `crc_ok` 只表示“各分片 CRC 通过”，不再暗示整帧 CRC；`crc_scope="fragment"`、`crc_calc/crc_recv` 仍为 0。
- **下行解码输出变化**：下行帧 elements 从 1 条「下行报文」摘要变为“摘要 + 结构化字段 + AUX”；依赖旧摘要格式的调用方需同步（`下行报文` 元素保留在首位）。
- **脱敏范围扩大**：下行「新密码」「密码PW」在 CLI/Web 默认显示 `****`（库 API 仍返回原始值）。
- 正常分帧（同一突发内到达）不误判：既有 `test_b0_two_frames_equal_single` 等 15 项分帧用例保持通过。

## 3. 验证证据（2026-12-02 实测）

```bash
$ bash scripts/check.sh
结果: 12/12 个套件全部通过          # exit 0

$ cd sl651-toolkit && python3 -m pytest -q tests
206 passed in 5.56s

# 重组歧义：DIVS=2 到达后 120ms 再来 DIVS=1（阈值 50ms）
#   → reassembled=True, reassembly_ambiguous=True, crc_ok=False, crc_scope="fragment"
#   → strict_reassembly=True 时输出 []，errors 含“分帧重组歧义…已丢弃”
# 下行解码：设置时钟 → “设置时钟: 2026-05-02 10:20:30 周… / 密码PW / 时间标签Tp”
#   设置充值量 → 1234 m³；设置水质 → 水质上限:水温 1234.5 / pH 67.89
#   修改密码 → 新密码（CLI/Web 显示 ****）
#   查询时钟 → 仅「下行报文」（查询帧无 AUX，符合附录 B）
```

## 4. 未修复 / 明确排期（Batch 3 候选）

- v3.2 `F-02` 旧双 `01 01` 方言正文解析（elements 为空或垃圾要素，结果受帧内流水号影响，绝不等于正确要素）；
- v3.2 `F-03/F-05` 家族：`f_len==0` 静默截断、40H/42H A 开头 HEX 误判、编码器容器形状 `ValueError`；
- 模拟器 `F-31/F-32/F-34/F-35/F-36`、Web `F-40/S-6`、CLI `F-39/F-41`、架构项 `A-1/A-3/T-04`；
- 历史提交手机号清理（待业主批准）。
