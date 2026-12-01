#!/usr/bin/env python3
"""模拟器端到端集成测试。

覆盖：
- StationRunner._run 全链路（生成要素 → 编码 → 发送 → 解码断言）
- 雨量站加报边沿（真实 _run 路径）
- TcpSender 真实 TCP 收发（本地 socket 服务端）
"""

from __future__ import annotations

import socket
import sys
import threading
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sl651 import SL651Decoder, SL651Encoder
from simulator import RainStation, WaterLevelStation
from simulator.engine import SimulatorEngine, StationRunner
from simulator.sender import Sender, TcpSender

FAILURES: list[str] = []


class RecordingSender(Sender):
    """内存发送器，记录所有发出的报文。"""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send(self, hex_msg: str, station_addr: str = "") -> bool:
        self.sent.append((hex_msg, station_addr))
        return True

    def close(self) -> None:
        pass


def _drive(runner: StationRunner, cycles: int) -> None:
    """驱动 StationRunner._run 指定周期后停止。"""
    counter = {"n": 0}

    def fake_wait(_timeout):
        counter["n"] += 1
        if counter["n"] >= cycles:
            runner._stop.set()

    runner._stop.wait = fake_wait  # type: ignore[method-assign]
    runner._run()


def test_engine_water_level_end_to_end() -> None:
    """水位站：引擎全链路 3 周期，每帧可解码且要素正确。"""
    sender = RecordingSender()
    station = WaterLevelStation("1234567890", base_level=5.0)
    enc = SL651Encoder(station_addr="1234567890", station_type=0x48)
    runner = StationRunner(station, enc, sender, interval=0.0, function_code=0x32)
    _drive(runner, 3)

    assert len(sender.sent) == 3, f"应发送 3 帧, 实际 {len(sender.sent)}"
    decoder = SL651Decoder()
    for hex_msg, addr in sender.sent:
        assert addr == "1234567890"
        r = decoder.decode_hex(hex_msg)
        assert r.crc_ok, "CRC 应通过"
        assert r.function_code == 0x32
        assert r.station_addr == "1234567890"
        codes = {e.code for e in r.elements}
        assert "39" in codes and "38" in codes, f"缺要素: {codes}"
    print(f"    3 帧全链路解码通过 ({len(sender.sent)} 帧)")


def test_engine_rain_alert_edge() -> None:
    """雨量站：持续降雨 3 周期只加报 1 次。"""
    sender = RecordingSender()
    station = RainStation("1234567892")
    enc = SL651Encoder(station_addr="1234567892", station_type=0x50)
    runner = StationRunner(station, enc, sender, interval=0.0,
                           enable_alert=True)
    station.rain_gen.raining = True
    station.rain_gen.rain_remaining_minutes = 9999
    _drive(runner, 3)

    decoder = SL651Decoder()
    funcs = [decoder.decode_hex(h).function_code for h, _ in sender.sent]
    assert funcs.count(0x32) == 3, f"应 3 条定时报: {funcs}"
    assert funcs.count(0x33) == 1, f"应只加报 1 次: {funcs}"
    print(f"    定时报={funcs.count(0x32)}, 加报={funcs.count(0x33)} OK")


def test_engine_add_station() -> None:
    """SimulatorEngine.add_station 注册站点且不崩。"""
    engine = SimulatorEngine(RecordingSender())
    engine.add_station(WaterLevelStation("1234567890"))
    engine.add_station(RainStation("1234567892"))
    assert len(engine.runners) == 2
    print("    2 站点注册 OK")


def test_tcp_sender_end_to_end() -> None:
    """TcpSender 真实 TCP 收发：本地服务端收到完整帧并可解码。"""
    received: list[bytes] = []
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]

    def server() -> None:
        try:
            conn, _ = srv.accept()
        except OSError:
            return
        conn.settimeout(2.0)
        data = b""
        try:
            while True:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                data += chunk
                if len(data) >= 14:
                    body_len = ((data[11] & 0x0F) << 8) | data[12]
                    if len(data) >= 14 + body_len + 3:
                        break
        except socket.timeout:
            pass
        received.append(data)
        conn.close()

    thread = threading.Thread(target=server, daemon=True)
    thread.start()

    enc = SL651Encoder(station_addr="1234567890", station_type=0x48)
    frame = enc.build_timing_frame([(0x39, 5.123, 4, 3)],
                                   obs_time=datetime(2026, 9, 14, 10, 0))
    sender = TcpSender("127.0.0.1", port, timeout=3)
    try:
        ok = sender.send(frame.hex().upper(), "1234567890")
        assert ok, "TCP 发送应成功"
        thread.join(timeout=3)
    finally:
        sender.close()
        srv.close()

    assert received, "服务端未收到数据"
    r = SL651Decoder().decode(received[0])
    assert r.crc_ok, "TCP 收到的帧 CRC 应通过"
    assert r.function_code == 0x32
    wl = [e for e in r.elements if e.code == "39"]
    assert wl and abs(float(wl[0].value) - 5.123) < 0.001, \
        f"水位值不符: {[e.value for e in wl]}"
    print(f"    TCP 收到 {len(received[0])} 字节, 解码通过")


def test_rain_total_accum_nonresetting() -> None:
    """0x26 降水量累计值为不归零累计，跨日不重置（C5）。"""
    station = RainStation("1234567892")
    station.rain_gen.raining = True
    station.rain_gen.rain_intensity = 1.0
    station.rain_gen.rain_remaining_minutes = 10 ** 9

    def _elem(code: int, tick: int) -> float:
        station.tick = tick
        for g, v, _l, _d in station.generate_elements():
            if g == code:
                return v
        raise AssertionError(f"未生成要素 0x{code:02X}")

    # 同日多次
    v1 = _elem(0x26, 0)
    v2 = _elem(0x26, 100)
    assert v2 >= v1 > 0, f"累计值应递增: {v1} -> {v2}"
    # 跨日：0x20 当前日累计归零，0x1F 日降水量保留上一日总量；0x26 不归零
    current_before = _elem(0x20, 1439)
    current_after = _elem(0x20, 1440)
    prev_day = _elem(0x1F, 1440)
    total_after = _elem(0x26, 1440)
    assert current_after < current_before, "0x20 当前降水量应跨日归零"
    assert abs(prev_day - current_before) < 0.11, f"0x1F 日降水量应为上一日累计: {prev_day} != {current_before}"
    assert total_after >= v2, f"累计值跨日不应重置: {v2} -> {total_after}"
    print(f"    0x26 不归零累计 OK (当前日:{current_before}->{current_after}, "
          f"上一日:{prev_day}, 累计:{v1}->{total_after})")



# ----------------------------------------------------------------------
# v3.3 复核修复：幽灵降雨/时间步长、引擎生命周期、interval 校验
# ----------------------------------------------------------------------

def test_rain_ghost_and_time_step() -> None:
    """降雨结束不得留下幽灵雨强；按 minutes 累计（300s 间隔按 5 分钟计）。"""
    import random
    from simulator.generators import RainGenerator

    # 1) 干期幽灵：任一 seed 下，降雨结束那一 tick 后强度必须为 0，且后续晴天不累计
    ghost = []
    for seed in range(100):
        random.seed(seed)
        g = RainGenerator(raining=True, rain_intensity=1.0,
                          rain_remaining_minutes=1)
        g.next(0)  # 本次结束（remaining 1 - 1 = 0）
        if g.raining or g.rain_intensity != 0.0:
            ghost.append((seed, g.raining, g.rain_intensity))
    assert not ghost, f"降雨结束后仍有幽灵雨强: {ghost[:3]}"

    # 结束后进入晴天：屏蔽“再次起雨”的随机事件，确认晴天不再累计
    from unittest.mock import patch
    import simulator.generators as _gen_mod
    random.seed(0)
    g = RainGenerator(raining=True, rain_intensity=1.0,
                      rain_remaining_minutes=1)
    g.next(0)  # 本次降雨结束
    before = g.daily_accum
    with patch.object(_gen_mod.random, "random", return_value=1.0):
        for tick in range(1, 61):
            g.next(tick)
    assert not g.raining, "屏蔽起雨后不应再下雨"
    assert g.daily_accum == before, f"晴天仍在累计幽灵雨量: {before} → {g.daily_accum}"

    # 2) 时间步长：1mm/min × 5 分钟 = 5mm（±强度扰动量级）
    random.seed(42)
    g2 = RainGenerator(raining=True, rain_intensity=1.0,
                       rain_remaining_minutes=1000)
    d1, _h, _i = g2.next(0, 5.0)
    assert 4.0 <= d1 <= 6.0, f"5 分钟步长累计应≈5mm，实际 {d1}"
    d2, _h, _i = g2.next(5, 5.0)
    assert 8.0 <= d2 <= 12.0, f"10 分钟累计应≈10mm，实际 {d2}"
    print("    幽灵降雨/时间步长 OK")


def test_engine_lifecycle() -> None:
    """引擎 stop() 可停、拒绝二次 start、致命错误向上抛出（v3.2 F-27/F-28）。"""
    import threading
    import time
    from simulator.sender import SendError

    class _S:
        def __init__(self):
            self.n = 0

        def send(self, hex_msg, station_addr=""):
            self.n += 1
            return True

        def close(self):
            pass

    class _Fail(_S):
        def send(self, hex_msg, station_addr=""):
            raise SendError("模拟 mqttx 缺失")

    # 1) stop() 让 start() 退出
    s = _S()
    eng = SimulatorEngine(s)
    eng.add_station(WaterLevelStation("1234567890"), interval=0.05)
    th = threading.Thread(target=eng.start, daemon=True)
    th.start()
    time.sleep(0.3)
    assert th.is_alive(), "start() 应在运行"
    eng.stop()
    th.join(timeout=2)
    assert not th.is_alive(), "stop() 后 start() 线程未退出"
    n_after = s.n
    time.sleep(0.15)
    assert s.n == n_after, "stop() 后仍有站点线程在发送"

    # 2) 二次 start 拒绝
    eng2 = SimulatorEngine(_S())
    eng2.add_station(WaterLevelStation("1234567890"), interval=0.05)
    th2 = threading.Thread(target=lambda: eng2.start(), daemon=True)
    th2.start()
    time.sleep(0.15)
    try:
        eng2.start()
    except RuntimeError:
        pass
    else:
        raise AssertionError("重复 start() 未抛 RuntimeError")
    finally:
        eng2.stop()
        th2.join(timeout=2)

    # 3) 子线程致命错误向上抛
    eng3 = SimulatorEngine(_Fail())
    eng3.add_station(WaterLevelStation("1234567890"), interval=0.05)
    try:
        eng3.start()
    except SendError:
        pass
    else:
        raise AssertionError("站点 SendError 未向上传播")
    print("    引擎生命周期 OK")


def test_interval_validation() -> None:
    """interval 必须为有限正数：NaN/0/负数不得进入引擎（audit v3.3 忙循环）。"""
    import math
    eng = SimulatorEngine(RecordingSender())
    for bad in (float("nan"), float("inf"), 0, -1, 0.0):
        try:
            eng.add_station(WaterLevelStation("1234567890"), interval=bad)
        except (ValueError, RuntimeError):
            continue
        raise AssertionError(f"interval={bad!r} 未拒绝")
    eng.add_station(WaterLevelStation("1234567890"), interval=300)
    assert len(eng.runners) == 1
    # CLI 校验同样拒绝 NaN
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    import simulate_cli
    for bad in (float("nan"), float("inf"), 0, -5, "300"):
        try:
            simulate_cli._validate_interval(bad)
        except ValueError:
            continue
        raise AssertionError(f"simulate_cli interval={bad!r} 未拒绝")
    print("    interval 校验 OK")


def main() -> int:
    print("=" * 60)
    print("模拟器端到端集成测试")
    print("=" * 60)
    tests = [
        ("引擎水位站全链路", test_engine_water_level_end_to_end),
        ("引擎雨量加报边沿", test_engine_rain_alert_edge),
        ("引擎站点注册", test_engine_add_station),
        ("TcpSender 端到端", test_tcp_sender_end_to_end),
        ("0x26 不归零累计", test_rain_total_accum_nonresetting),
        ("幽灵降雨/时间步长", test_rain_ghost_and_time_step),
        ("引擎生命周期", test_engine_lifecycle),
        ("interval 校验", test_interval_validation),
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
    print("✅ 模拟器集成测试全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
