#!/usr/bin/env python3
"""v1.4.0 协议契约/边界回归测试（审计 v2.5/v2.6/补充 L-12~L-17）。"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from sl651 import SL651Decoder, SL651Encoder
from sl651.bcd import datetime_to_bcd
from sl651.crc import crc16
from sl651.errors import DecodeError, EncodeError, ProtocolError
from sl427 import SL427Decoder, SL427Encoder, encode_address, make_ctrl

FAILURES: list[str] = []


def _expect_encode_error(fn, label: str) -> None:
    try:
        fn()
    except EncodeError:
        return
    except Exception as e:  # noqa: BLE001
        raise AssertionError(f"{label} 泄漏 {type(e).__name__}: {e}") from e
    raise AssertionError(f"{label} 未抛 EncodeError")


def _enc427() -> SL427Encoder:
    return SL427Encoder(encode_address(1, 110108, 1284))


def test_exception_identity() -> None:
    from sl651.decoder import DecodeError as D2
    from sl651.encoder import EncodeError as E2
    from sl427.decoder import DecodeError as D3
    from sl427.encoder import EncodeError as E3
    assert EncodeError is E2 is E3
    assert DecodeError is D2 is D3
    assert issubclass(EncodeError, ProtocolError)
    print("    4 个异常类别名同一性 OK")


def test_encoder_invalid_inputs() -> None:
    enc = SL651Encoder(center_addr=1, station_addr="1234567890", password=0, station_type=0x48)
    cases = [
        (lambda: enc.build_timing_frame([(0x1FF, 1.0, 2, 1)]), "guide 0x1FF"),
        (lambda: enc.build_timing_frame([(-1, 1.0, 2, 1)]), "guide -1"),
        (lambda: enc.build_timing_frame([(0x39, float("nan"), 4, 3)]), "NaN"),
        (lambda: enc.build_timing_frame([(0x39, float("inf"), 4, 3)]), "inf"),
        (lambda: enc.build_timing_frame([(0x39, "1.0", 4, 3)]), "str value"),
        (lambda: enc.build_timing_frame([(0x39, 1.0, 4, 3)], obs_time=datetime(1999, 1, 1)), "year 1999"),
        (lambda: enc.build_timing_frame([(0x39, 1.0, 4, 3)], obs_time=datetime(2100, 1, 1)), "year 2100"),
        (lambda: enc.build_frame(0x32, b"", direction=2), "direction 2"),
        (lambda: enc.build_frame(0x32, b"", end_marker=0x1FF), "end_marker 0x1FF"),
    ]
    for fn, label in cases:
        _expect_encode_error(fn, label)

    e427 = _enc427()
    _expect_encode_error(lambda: e427.build_heartbeat(-1), "heartbeat -1")
    _expect_encode_error(lambda: e427.build_heartbeat(0x00), "heartbeat 0x00")
    for mode in (-1, 4, 255):
        _expect_encode_error(lambda m=mode: e427.build_set_work_mode(m), f"mode {mode}")
    _expect_encode_error(lambda: e427.build_self_report_84(100), "voltage 100")
    _expect_encode_error(lambda: e427.build_self_report_84(float("nan")), "voltage NaN")
    _expect_encode_error(lambda: e427.build_self_report_c0(0x02, b"\x00" * 4, alarm=-1), "alarm -1")
    _expect_encode_error(lambda: e427.build_query_response(0x01, b"\x00" * 3, state=70000), "state 70000")
    print("    SL651/SL427 非法输入全部 EncodeError OK")


def test_hourly_bounds_and_def_byte() -> None:
    enc = SL651Encoder(center_addr=1, station_addr="1234567890", password=0, station_type=0x48)
    body = enc.build_hourly_body([None] * 12, 1.0, 12.0, obs_time=datetime(2026, 1, 1))
    assert body[body.index(0xF5) + 1] == 0xC0, "F5 定义符应为 0xC0（0 位小数）"
    _expect_encode_error(
        lambda: enc.build_hourly_body([-1.0] * 12, 1.0, 12.0), "负水位")
    _expect_encode_error(
        lambda: enc.build_hourly_body([655.35] * 12, 1.0, 12.0), "水位 655.35")
    _expect_encode_error(
        lambda: enc.build_hourly_body([1.0] * 12, 1.0, 12.0,
                                      rain_amounts=[25.5] * 12), "雨量 25.5")
    _expect_encode_error(
        lambda: enc.build_hourly_body([1.0] * 12, 1.0, 12.0,
                                      rain_amounts=[-0.1] * 12), "负雨量")
    # 合法边界
    body = enc.build_hourly_body([655.34] * 12, 1.0, 12.0,
                                 rain_amounts=[25.4] * 12,
                                 obs_time=datetime(2026, 1, 1))
    r = SL651Decoder().decode(enc.build_frame(0x34, body))
    assert r.crc_ok
    print("    小时报边界/F5 定义符 OK")


def test_address_roundtrip() -> None:
    for admin in (110000, 110105, 710000, 820000):
        addr = encode_address(1, admin, 123)
        enc = SL427Encoder(addr)
        r = SL427Decoder().decode(enc.build_heartbeat())
        assert "方式1" in r.addr_display, (admin, r.addr_display)
    for bad in (0, 9999, 100000, 830000, 1000000):
        _expect_encode_error(lambda b=bad: encode_address(1, b, 1), f"admin_code {bad}")
    default = SL427Encoder()
    r = SL427Decoder().decode(default.build_heartbeat())
    assert "方式1" in r.addr_display, r.addr_display
    print("    地址方式 1 往返/边界 OK")


def test_a_pad_bcd() -> None:
    enc = SL651Encoder(center_addr=1, station_addr="1234567890", password=0, station_type=0x48)
    frame = enc.build_set_param_frame(
        [(0x05, 13800138000, 6, 0)], a_pad_guides={0x05})  # 占位示例号
    r = SL651Decoder().decode(frame)
    elems = [e for e in r.elements if e.code == "05"]
    assert elems and elems[0].value == 13800138000, [(e.code, e.value) for e in r.elements]  # 占位示例号
    assert any("A 补齐" in w for w in r.warnings), r.warnings

    # 非配置帧路径仍拒绝 A 补齐
    body = (bytes([0xF1, 0xF1]) + enc.station_addr_bytes + bytes([0x4B, 0xF0, 0xF0])
            + bytes.fromhex("2601010100") + bytes([0x05, 0x30])
            + bytes.fromhex("A13800138000"))
    r2 = SL651Decoder().decode(enc.build_frame(0x32, body))
    elems2 = [e for e in r2.elements if e.code == "05"]
    assert elems2 and elems2[0].value == "-", [(e.code, e.value) for e in r2.elements]
    print("    A 补齐 BCD（仅 40H~43H）OK")


def test_comprehensive_and_fill() -> None:
    enc = _enc427()
    # bit5 流量(10B: 流量5B + 累计水量5B) + bit6 水位 + bit7 雨量
    payload = (bytes([0xE0]) + b"\xAA" * 10
               + bytes.fromhex("45230001") + bytes.fromhex("001000")
               + b"\x00" * 4)
    frame = enc.build_frame(0xB0, make_ctrl(1, 0x0E), payload)
    r = SL427Decoder().decode(frame)
    by_name = {e.name: e for e in r.elements}
    assert by_name["流量"].value == "-", by_name["流量"].value
    assert by_name["累计水量"].value == "-", by_name["累计水量"].value
    assert by_name["水位"].raw != by_name["雨量"].raw
    assert by_name["水位"].value != by_name["雨量"].value

    # 标量填充不再静默省略
    frame2 = enc.build_frame(0xB0, make_ctrl(1, 0x01), b"\xAA" * 3 + b"\x00" * 4)
    r2 = SL427Decoder().decode(frame2)
    assert r2.elements and r2.elements[0].name == "雨量" and r2.elements[0].value == "-"

    # 信道 0xFF/0xAA 降级为“无”
    for fill in (b"\xFF", b"\xAA"):
        frame3 = enc.build_frame(0x65, make_ctrl(1, 0x00),
                                 b"\x01" + b"\x00" * 7 + fill)
        r3 = SL427Decoder().decode(frame3)
        ch = [e for e in r3.elements if e.name == "备用信道"]
        assert ch and ch[0].value == "无", ch
    print("    综合参数/标量填充/信道 0xFF OK")


def test_0d_contexts() -> None:
    enc = _enc427()
    tp = bytes.fromhex("00300002112600")

    def c0(data: bytes):
        return SL427Decoder().decode(
            enc.build_frame(0xC0, make_ctrl(1, 0x0D), data))

    r = c0(bytes.fromhex("6012") + bytes.fromhex("0100") + bytes.fromhex("0200") + tp)
    assert any(e.value == "12.60" for e in r.elements), [(e.name, e.value) for e in r.elements]

    r = c0(bytes.fromhex("0100") + bytes.fromhex("0200"))
    assert not any(e.name == "电压/报警状态" for e in r.elements), [(e.name, e.value) for e in r.elements]
    assert any("C0" in w for w in r.warnings)

    r = c0(bytes.fromhex("01000000") + bytes.fromhex("0100")
           + bytes.fromhex("0200") + tp)
    assert not any(e.name == "电压/报警状态" for e in r.elements)
    assert any("0x0D" in w for w in r.warnings)

    r = SL427Decoder().decode(enc.build_query_response(
        0x0D, bytes.fromhex("6012"), alarm=1, state=2))
    assert any(e.value == "12.60" for e in r.elements)

    r = SL427Decoder().decode(enc.build_self_report_84(12.34))
    assert any(e.value == "12.34" for e in r.elements)

    # 81 + 0x0D + 非空 D：按 §7.5.2b「其他参数无中间字节」降级为原始摘要
    r = SL427Decoder().decode(enc.build_self_report_81(
        0x0D, bytes.fromhex("6012"), alarm=1, state=2))
    assert not any(e.name == "电压/报警状态" for e in r.elements), \
        [(e.name, e.value) for e in r.elements]
    assert any(e.name == "0x0D 参数原始数据" and "6012" in str(e.value)
               for e in r.elements), [(e.name, e.value) for e in r.elements]
    assert any("0x0D" in w for w in r.warnings), r.warnings
    print("    0x0D 上下文矩阵 OK")


def test_45h_reserved_bits() -> None:
    enc = SL651Encoder(center_addr=1, station_addr="1234567890", password=0, station_type=0x4B)
    obs = datetime_to_bcd(datetime(2026, 1, 1))[:5]
    body = (bytes([0xF1, 0xF1]) + enc.station_addr_bytes + bytes([0x4B, 0xF0, 0xF0])
            + obs + bytes([0x45, 0x20]) + bytes.fromhex("00001000"))
    r = SL651Decoder().decode(enc.build_frame(0x32, body))
    assert any("保留位" in w for w in r.warnings), r.warnings
    assert len([e for e in r.elements if e.code.startswith("BIT")]) == 12
    body0 = (bytes([0xF1, 0xF1]) + enc.station_addr_bytes + bytes([0x4B, 0xF0, 0xF0])
             + obs + bytes([0x45, 0x20]) + bytes.fromhex("00000000"))
    r0 = SL651Decoder().decode(enc.build_frame(0x32, body0))
    assert not any("保留位" in w for w in r0.warnings), r0.warnings
    print("    45H 位宽/保留位 OK")


def test_cli_masking() -> None:
    sample = ("7E7E2500418D23370000320030020C06230601010314F1F100418D23374B"
              "F0F0230601010020190000003B23000378652219000000261900000038121285035AC6")
    cli = PROJECT_ROOT / "tools" / "decode_cli.py"
    out = subprocess.run([sys.executable, str(cli), "sl651", "--hex", sample],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert "7E7E…" in out.stdout and sample not in out.stdout, "text 输出泄漏完整报文"
    assert "中心站地址    : **" in out.stdout, out.stdout
    assert "00********" in out.stdout, out.stdout

    out_raw = subprocess.run([sys.executable, str(cli), "sl651", "--hex", sample, "--show-raw"],
                             capture_output=True, text=True)
    assert sample in out_raw.stdout, "--show-raw 应显示完整报文"

    bad = subprocess.run(
        [sys.executable, str(cli), "sl651", "--hex", "7E7E0100000000000000DEAD0032", "-o", "json"],
        capture_output=True, text=True)
    data = json.loads(bad.stdout)
    assert bad.returncode == 2
    assert data["errors"] and "7E7E…" in data["errors"][0]["message"]
    assert "7E7E0100000000000000DEAD0032" not in bad.stdout

    # SL427 地址域同样脱敏
    hex427 = _enc427().build_heartbeat().hex().upper()
    out427 = subprocess.run([sys.executable, str(cli), "sl427", "--hex", hex427],
                            capture_output=True, text=True)
    assert out427.returncode == 0, out427.stderr
    assert "110108" not in out427.stdout and "1284" not in out427.stdout
    assert "方式1" in out427.stdout and "已脱敏" in out427.stdout
    print("    CLI 脱敏/--show-raw OK")


def test_simulator_config_validators() -> None:
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import simulate_cli
    assert simulate_cli._validate_function_code("0x33") == 0x33
    assert simulate_cli._validate_function_code(0x32) == 0x32
    for bad in (33, "0x34", "abc", True, 1.5):
        try:
            simulate_cli._validate_function_code(bad)
            raise AssertionError(f"function_code {bad!r} 应拒绝")
        except ValueError:
            pass
    assert simulate_cli._validate_alert_threshold(0.05) == 0.05
    for bad in (-1, "x", float("nan")):
        try:
            simulate_cli._validate_alert_threshold(bad)
            raise AssertionError(f"alert_threshold {bad!r} 应拒绝")
        except ValueError:
            pass
    print("    YAML function_code/alert_threshold 校验 OK")


def test_tcp_sender_reconnect_sleep_outside_lock() -> None:
    import simulator.sender as sender_mod
    snd = sender_mod.TcpSender("127.0.0.1", 1, timeout=0.05,
                               reconnect=True, reconnect_delay=0.05)
    orig_sleep = sender_mod.time.sleep
    violations = []

    def fake_sleep(seconds):
        if snd._lock.locked():
            violations.append(seconds)
        orig_sleep(0)

    sender_mod.time.sleep = fake_sleep
    try:
        assert snd.send("00") is False
    finally:
        sender_mod.time.sleep = orig_sleep
    assert not violations, "重连等待不应持有 TcpSender._lock"
    print("    TcpSender 重连等待在锁外 OK")


def test_false_length_resync() -> None:
    """v2.5 M-3 / v2.6 feed: 谎报长度不得阻塞后续合法帧。"""
    enc651 = SL651Encoder(center_addr=1, station_addr="1234567890",
                          password=0, station_type=0x48)
    good651 = enc651.build_timing_frame([(0x39, 1.0, 4, 3)])
    bad651 = b"\x7E\x7E" + b"\x00" * 9 + b"\xFF\xFF" + b"\x02" + b"\x00" * 3
    d651 = SL651Decoder()
    out = d651.feed(bad651 + good651)
    assert len(out) == 1 and out[0].crc_ok, f"SL651 谎报长度阻塞: {len(out)}"

    enc427 = _enc427()
    good427 = enc427.build_heartbeat()
    bad427 = b"\x68\xFF\x68" + b"\x00" * 3
    d427 = SL427Decoder()
    out = d427.feed(bad427 + good427)
    assert len(out) == 1, f"SL427 谎报长度阻塞: {len(out)}"
    print("    谎报长度重同步 OK")


def test_ascii_compliance() -> None:
    """L-1/L-2：ASCII 分类码用 ASCII 字符；SYN 包号按 HEX 解析。"""
    enc = SL651Encoder(center_addr=1, station_addr="1234567890",
                       password=0, station_type=0x4B)
    frame = enc.build_ascii_frame([("Z", "12.345")])
    r = SL651Decoder().decode(frame)
    assert r.station_type == "K" and r.station_type_name == "水库", (
        r.station_type, r.station_type_name)
    assert SL651Decoder()._extract_ascii_times(
        b"ST 1234567890 K TT 2306010100 Z 12.345 ")[3] == "水库"

    # M-1：pH 表键必须穿透运行时 lookup（pH/PH/ph）
    r_ph = SL651Decoder().decode(
        enc.build_ascii_frame([("pH", "7.2")]))
    ph = [e for e in r_ph.elements if e.code == "pH"]
    assert ph and ph[0].name == "pH", [(e.code, e.name) for e in r_ph.elements]

    # 旧 2 字符 HEX 分类码：仍兼容，但必须留 warning
    legacy = bytearray(frame)
    body = bytes(legacy[24:-5])
    body = body.replace(b" K ", b" 4B ", 1)
    ident = int(legacy[19:23], 16)
    new_len = len(body)
    legacy[19:23] = f"{ident & 0xF000:04X}".encode()
    legacy[20:23] = f"{new_len:03X}".encode()
    legacy = legacy[:24] + body + legacy[24 + len(bytes(frame[24:-5])):]
    legacy = legacy[:-4] + f"{crc16(bytes(legacy[:-4])):04X}".encode()
    r_legacy = SL651Decoder().decode(bytes(legacy))
    assert any("2 字符 HEX" in w for w in r_legacy.warnings), r_legacy.warnings

    def ascii_syn(body: bytes, seq: int, total: int) -> bytes:
        body_len = 6 + len(body)
        ident = f"{body_len:04X}".encode()
        pkt = f"{total:03X}{seq:03X}".encode()
        f = (b"\x01" + b"01" + b"1234567890" + b"0000" + b"32"
             + ident + b"\x16" + pkt + body + b"\x03")
        crc = crc16(f)
        return f + f"{crc:04X}".encode()

    syn = ascii_syn(b"Z 12.345 ", 1, 10)
    dec = SL651Decoder()
    assert dec.feed(syn) == []
    assert not dec.errors, dec.errors
    assert len(dec._pending) == 1
    print("    ASCII 分类码 K + SYN 10 包（HEX）OK")


def test_yaml_center_password() -> None:
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    import simulate_cli
    assert simulate_cli._validate_center(1) == 1
    assert simulate_cli._validate_password(0) == 0
    for bad in ("2", 0, 255, True):
        try:
            simulate_cli._validate_center(bad)
            raise AssertionError(f"center {bad!r} 应拒绝")
        except ValueError:
            pass
    for bad in ("0", -1, 65536, True):
        try:
            simulate_cli._validate_password(bad)
            raise AssertionError(f"password {bad!r} 应拒绝")
        except ValueError:
            pass
    print("    YAML center/password 类型/范围 OK")


def test_ascii_syn_reassembly_and_partial() -> None:
    """ASCII SYN：分包直解安全降级；完整 9 包可重组出要素。"""
    def ascii_syn(body: bytes, seq: int, total: int) -> bytes:
        body_len = 6 + len(body)
        ident = f"{body_len:04X}".encode()
        pkt = f"{total:03X}{seq:03X}".encode()
        f = (b"\x01" + b"01" + b"1234567890" + b"0000" + b"32"
             + ident + b"\x16" + pkt + body + b"\x03")
        crc = crc16(f)
        return f + f"{crc:04X}".encode()

    body = b"0001" + b"230601010000" + b"Z 12.345 "
    chunks = [body[i:i + 3] for i in range(0, len(body), 3)]
    packets = [ascii_syn(c, i + 1, len(chunks)) for i, c in enumerate(chunks)]

    partial = SL651Decoder().decode(packets[0])
    assert partial.elements == []
    assert any("SYN 分包帧" in w for w in partial.warnings), partial.warnings

    single = SL651Decoder().decode(ascii_syn(body, 1, 1))
    assert any(e.code == "Z" and abs(float(e.value) - 12.345) < 1e-9
               for e in single.elements), [(e.code, e.value) for e in single.elements]

    dec = SL651Decoder()
    out = dec.feed(b"".join(packets))
    assert len(out) == 1, f"应重组 1 帧: {dec.errors[:2]}"
    assert out[0].reassembled and out[0].packet_count == len(chunks)
    assert any(e.code == "Z" and abs(float(e.value) - 12.345) < 1e-9
               for e in out[0].elements), [(e.code, e.value) for e in out[0].elements]
    print("    ASCII SYN 9 包重组 + 分包降级 OK")



# ----------------------------------------------------------------------
# v3.3 复核修复：统一脱敏 / mqttx 成功语义 / CLI 退出码（audit_review_v3.3）
# ----------------------------------------------------------------------

def test_redact_shared_module() -> None:
    """CONTRACTS INV-8：统一脱敏模块覆盖站址/密码/elements 密码与地址类要素。"""
    from sl651.redact import redact_message_dict
    raw = {
        "center_addr": "01",
        "station_addr": "1234567890",
        "password": "00",
        "elements": [
            {"name": "水位", "value": 12.345, "raw": "45230100"},
            {"name": "旧密码", "value": "0x1111", "raw": "1111"},
            {"name": "新密码", "value": "0xABCD", "raw": "ABCD"},
            {"name": "站点地址", "value": "方式1 行政区划: 110000 站址: 1", "raw": "1100000100"},
            {"name": "主信道", "value": "IPV4 01020304050607", "raw": "0201020304050607"},
        ],
    }
    out = redact_message_dict(raw)
    assert out["password"] == "****"
    assert out["center_addr"] == "**"
    assert out["station_addr"].endswith("********")
    by = {e["name"]: e for e in out["elements"]}
    assert by["水位"]["value"] == 12.345  # 普通要素不脱敏
    for name in ("旧密码", "新密码", "站点地址", "主信道"):
        assert by[name]["value"] == "****" and by[name]["raw"] == "****", (name, by[name])
    # SL427 地址域
    out2 = redact_message_dict({"addr": "方式1 行政区划: 110000 站址: 1"})
    assert out2["addr"].startswith("方式1") and "****" in out2["addr"]
    print("    统一脱敏模块 OK")


def test_mqttx_false_success() -> None:
    """v3.2 F-25 / audit v3.3：rc=0 但输出含 ECONNREFUSED 时必须判失败。"""
    import subprocess as sp
    from simulator import sender as sender_mod

    class _Result:
        def __init__(self, rc, stdout="", stderr=""):
            self.returncode = rc
            self.stdout = stdout
            self.stderr = stderr

    orig = sender_mod.subprocess.run
    try:
        # 1) 连接失败的典型输出（rc 仍为 0）
        sender_mod.subprocess.run = lambda *a, **k: _Result(
            0, stdout="- Connecting...", stderr="✖ Error: connect ECONNREFUSED 127.0.0.1:1")
        mq = sender_mod.MqttxSender("127.0.0.1", 1, timeout=1)
        assert mq.send("7E7E00", "0000000001") is False, "连接失败不得返回 True"

        # 2) 正常发布（无错误输出）
        sender_mod.subprocess.run = lambda *a, **k: _Result(0, stdout="✔ Published")
        assert mq.send("7E7E00", "0000000001") is True

        # 3) 非 0 返回码
        sender_mod.subprocess.run = lambda *a, **k: _Result(1, stderr="boom")
        assert mq.send("7E7E00", "0000000001") is False
    finally:
        sender_mod.subprocess.run = orig
    print("    mqttx 成功语义 OK")


def test_cli_crc_exit_code() -> None:
    """CRC 失败不得以退出码 0 掩盖；错误输出走 stderr（audit v3.3）。"""
    import subprocess as sp
    good = ("7E7E1000123456781234320025020003140612020000F1F1001234567848F0F01406"
            "1202002019000055071900021538121290033D9E")
    bad = good[:-1] + "F"  # 破坏 CRC 末位
    cli = PROJECT_ROOT / "tools" / "decode_cli.py"
    r_ok = sp.run([sys.executable, str(cli), "sl651", "--hex", good],
                  capture_output=True, text=True)
    assert r_ok.returncode == 0, (r_ok.returncode, r_ok.stderr)
    assert "CRC 校验      : 通过" in r_ok.stdout
    r_bad = sp.run([sys.executable, str(cli), "sl651", "--hex", bad],
                   capture_output=True, text=True)
    assert r_bad.returncode == 2, f"CRC 失败应退出 2，实际 {r_bad.returncode}"
    assert "CRC" in r_bad.stderr, r_bad.stderr
    # 错误信息不得写入 stdout
    assert "解码失败" not in r_bad.stdout
    # 文本输出单位不重复（"5.5 mm  mm" 回归）
    assert "5.5 mm                    mm" not in r_ok.stdout
    print("    CLI CRC 退出码/单位输出 OK")



def test_sl427_downlink_redaction_and_display() -> None:
    """v1.7.0：下行命令帧脱敏（新密码/PW）+ 重组报文 CRC 语义展示。"""
    import time
    enc = _enc427()
    cli = PROJECT_ROOT / "tools" / "decode_cli.py"

    # 1) CLI JSON：修改密码帧 → 新密码/密码PW 均脱敏
    frame = enc.build_change_password(1234)
    out = subprocess.run([sys.executable, str(cli), "sl427",
                          "--hex", frame.hex(), "-o", "json"],
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    r0 = json.loads(out.stdout)["results"][0]
    by_name = {e["name"]: e for e in r0["elements"]}
    assert "新密码" in by_name and "密码PW" in by_name, by_name
    for name in ("新密码", "密码PW"):
        assert by_name[name]["value"] == "****" and by_name[name]["raw"] == "****", by_name[name]

    # 2) CLI 文本：同样脱敏
    out_txt = subprocess.run([sys.executable, str(cli), "sl427", "--hex", frame.hex()],
                             capture_output=True, text=True)
    assert out_txt.returncode == 0
    assert "新密码" in out_txt.stdout and "****" in out_txt.stdout
    assert "1234" not in out_txt.stdout.split("新密码")[1].splitlines()[0]

    # 3) 重组报文展示：分片逐片通过 / 歧义不可信
    sys.path.insert(0, str(PROJECT_ROOT / "tools"))
    from decode_cli import format_sl427
    payload = bytes.fromhex("6012") + bytes.fromhex("0100") + bytes.fromhex("0200")
    p2 = enc.build_frame(0xB0, make_ctrl(dir_=1, func_code=0x0D, div=1),
                         payload[:3], divs=2)
    p1 = enc.build_frame(0xB0, make_ctrl(dir_=1, func_code=0x0D, div=1),
                         payload[3:], divs=1)
    d = SL427Decoder()
    msgs = d.feed(p2) + d.feed(p1)
    assert len(msgs) == 1
    text = format_sl427(msgs[0])
    assert "分片逐片通过" in text and "0x00 / 0x00" not in text, text

    d2 = SL427Decoder(reassembly_gap_s=0.05)
    assert d2.feed(p2) == []
    time.sleep(0.12)
    ambiguous = d2.feed(p1)
    assert len(ambiguous) == 1 and ambiguous[0].reassembly_ambiguous
    text2 = format_sl427(ambiguous[0])
    assert "不可信" in text2 and "重组" in text2, text2
    print("    下行脱敏 + 重组 CRC 语义展示 OK")


def main() -> int:
    print("=" * 60)
    print("协议契约/边界回归测试")
    print("=" * 60)
    tests = [
        ("异常同一性", test_exception_identity),
        ("编码器非法输入", test_encoder_invalid_inputs),
        ("小时报边界", test_hourly_bounds_and_def_byte),
        ("地址往返", test_address_roundtrip),
        ("A 补齐 BCD", test_a_pad_bcd),
        ("填充/综合参数/信道", test_comprehensive_and_fill),
        ("0x0D 上下文", test_0d_contexts),
        ("45H 保留位", test_45h_reserved_bits),
        ("CLI 脱敏", test_cli_masking),
        ("模拟器配置校验", test_simulator_config_validators),
        ("TcpSender 锁外等待", test_tcp_sender_reconnect_sleep_outside_lock),
        ("谎报长度重同步", test_false_length_resync),
        ("ASCII 分类码/包号", test_ascii_compliance),
        ("YAML center/password", test_yaml_center_password),
        ("ASCII SYN 重组/降级", test_ascii_syn_reassembly_and_partial),
        ("统一脱敏模块", test_redact_shared_module),
        ("mqttx 成功语义", test_mqttx_false_success),
        ("CLI CRC 退出码", test_cli_crc_exit_code),
        ("SL427 下行脱敏/重组展示", test_sl427_downlink_redaction_and_display),
    ]
    for name, fn in tests:
        print(f">>> {name}")
        try:
            fn()
        except Exception as e:
            print(f"    ❌ 失败: {e}")
            import traceback
            traceback.print_exc()
            FAILURES.append(f"{name}: {e}")
    print()
    if FAILURES:
        print(f"❌ 失败 {len(FAILURES)} 项:")
        for f in FAILURES:
            print(f"  - {f}")
        return 1
    print("✅ 契约测试全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
