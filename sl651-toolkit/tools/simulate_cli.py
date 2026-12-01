#!/usr/bin/env python3
"""SL651 设备模拟器。

通过 mqttx CLI 或 TCP 发送 SL651 报文。

用法::

    # MQTTX 模式
    python simulate_cli.py --type water_level --addr 1234567890 \\
        --proto mqtt --broker 192.168.1.100:1883 --topic "hydro/{station_addr}/uplink"

    # TCP 模式（原始 SL651 帧）
    python simulate_cli.py --type water_level --addr 1234567890 \\
        --proto sl651 --target 192.168.1.100:5001

    # 多站点 YAML
    python simulate_cli.py --config stations.yaml
"""

from __future__ import annotations

import argparse
import logging
import math
import sys
from pathlib import Path

import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from simulator import (
    MqttxSender,
    RainStation,
    SoilStation,
    TcpSender,
    WaterLevelStation,
)
from simulator.engine import SimulatorEngine
from simulator.sender import SendError
from sl651.errors import EncodeError

STATION_MAP = {
    "water_level": WaterLevelStation,
    "rain": RainStation,
    "soil": SoilStation,
}

STATION_TYPE_MAP = {
    "water_level": 0x48,  # 河道
    "rain": 0x50,         # 降水
    "soil": 0x4D,         # 墒情
}


def parse_host_port(s: str, default_port: int = 1883) -> tuple[str, int]:
    parts = s.rsplit(":", 1)
    host = parts[0]
    if len(parts) > 1:
        try:
            port = int(parts[1])
        except ValueError:
            raise ValueError(f"端口不是数字: {s!r}")
        if not 1 <= port <= 65535:
            raise ValueError(f"端口超范围(1~65535): {port}")
    else:
        port = default_port
    if not host:
        raise ValueError(f"主机名为空: {s!r}")
    return host, port


def _validate_addr(addr: str) -> None:
    if len(addr) != 10 or any(c not in "0123456789abcdefABCDEF" for c in addr):
        raise ValueError(f"遥测站地址必须为 10 位十六进制: {addr!r}")


def _validate_interval(interval: float) -> None:
    # NaN 满足 `nan <= 0 == False`，历史实现会放行 → 引擎 int(nan) 抛错 → 子线程
    # 100% CPU 忙循环；必须显式拒绝非有限值（audit v3.3）。
    if (not isinstance(interval, (int, float)) or isinstance(interval, bool)
            or not math.isfinite(interval) or interval <= 0):
        raise ValueError(f"interval 必须为有限正数秒，当前: {interval!r}")


def _validate_function_code(value) -> int:
    """校验模拟器上报功能码；仅允许正文与定时报同构的 0x30/0x32/0x33。"""
    if isinstance(value, bool):
        raise ValueError(f"function_code 不能为布尔值: {value!r}")
    if isinstance(value, str):
        try:
            code = int(value, 16)
        except ValueError as e:
            raise ValueError(f"function_code 不是十六进制字符串: {value!r}") from e
    elif isinstance(value, int):
        code = value
    else:
        raise ValueError(f"function_code 必须是整数或十六进制字符串: {value!r}")
    allowed = {0x30, 0x32, 0x33}
    if code not in allowed:
        raise ValueError(
            f"function_code=0x{code:02X} 不被模拟器支持（允许: "
            + ", ".join(f"0x{x:02X}" for x in sorted(allowed))
            + "；0x31/0x34/0x35/0x36 正文结构不同）"
        )
    return code


def _validate_center(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"center 必须为整数: {value!r}")
    if not 1 <= value <= 254:
        raise ValueError(f"center 超范围(1~254): {value}")
    return value


def _validate_password(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"password 必须为整数: {value!r}")
    if not 0 <= value <= 0xFFFF:
        raise ValueError(f"password 超范围(0~65535): {value}")
    return value


def _validate_alert_threshold(value) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"alert_threshold 必须为数值: {value!r}")
    if value != value or value in (float("inf"), float("-inf")) or value < 0:
        raise ValueError(f"alert_threshold 必须为有限非负数: {value!r}")
    return float(value)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="SL651 设备模拟器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--type", choices=list(STATION_MAP), default="water_level",
                        help="站点类型 (默认 water_level)")
    parser.add_argument("--addr", default="1234567890",
                        help="遥测站地址，10位十六进制 (默认 1234567890)")
    parser.add_argument("--proto", choices=["mqtt", "sl651"], default="mqtt",
                        help="协议: mqtt (mqttx CLI) / sl651 (TCP) (默认 mqtt)")
    parser.add_argument("--broker", default="127.0.0.1:1883",
                        help="MQTT broker 地址:端口 (默认 127.0.0.1:1883)")
    parser.add_argument("--target", default="127.0.0.1:5001",
                        help="TCP 目标地址:端口 (默认 127.0.0.1:5001)")
    parser.add_argument("--topic", default="sl651/{station_addr}/uplink",
                        help="MQTT topic 模板，{station_addr} 占位 (默认 sl651/{station_addr}/uplink)")
    parser.add_argument("--username", default="", help="MQTT 用户名")
    parser.add_argument("--password", default="", help="MQTT 密码")
    parser.add_argument("--center", type=int, default=1,
                        help="中心站地址 (默认 1)")
    parser.add_argument("--pwd", type=int, default=0,
                        help="SL651 密码 (默认 0)")
    parser.add_argument("--interval", type=float, default=300.0,
                        help="上报间隔，秒 (默认 300)")
    parser.add_argument("--base-level", type=float, default=5.0,
                        help="水位基准值 (默认 5.0)")
    parser.add_argument("--function-code", type=lambda x: int(x, 16), default=0x32,
                        help="功能码 hex (默认 32=定时报)")
    parser.add_argument("--enable-alert", action="store_true", default=False,
                        help="启用加报（雨量站下雨时/水位站越限时发送0x33帧）")
    parser.add_argument("--alert-threshold", type=float, default=0.05,
                        help="水位站加报阈值，米 (默认 0.05)")
    parser.add_argument("--config", help="YAML 多站点配置文件")
    parser.add_argument("-v", "--verbose", action="store_true", help="详细日志")

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    logger = logging.getLogger("simulator")

    if args.config:
        return _load_config(args.config)

    station_cls = STATION_MAP[args.type]
    station_kwargs = {"station_addr": args.addr}
    if args.type == "water_level":
        station_kwargs["base_level"] = args.base_level

    try:
        _validate_addr(args.addr)
        _validate_interval(args.interval)
        station = station_cls(**station_kwargs)
    except ValueError as e:
        parser.error(str(e))
    station_type = STATION_TYPE_MAP[args.type]

    try:
        if args.proto == "mqtt":
            host, port = parse_host_port(args.broker, default_port=1883)
            sender = MqttxSender(
                host=host, port=port,
                username=args.username, password=args.password,
                topic_template=args.topic,
            )
        else:
            host, port = parse_host_port(args.target, default_port=5001)
            sender = TcpSender(host=host, port=port, reconnect=True)
    except ValueError as e:
        parser.error(str(e))

    try:
        engine = SimulatorEngine(sender)
        engine.add_station(
            station,
            center_addr=_validate_center(args.center),
            password=_validate_password(args.pwd),
            station_type=station_type,
            interval=args.interval,
            function_code=_validate_function_code(args.function_code),
            enable_alert=args.enable_alert,
            alert_threshold=_validate_alert_threshold(args.alert_threshold),
        )
        engine.start()
    except (EncodeError, ValueError) as e:
        parser.error(str(e))
    except SendError as e:
        logger.error(str(e))
        return 1

    return 0


def _load_config(config_path: str) -> int:
    try:
        import yaml
    except ImportError:
        print("需要 PyYAML: pip install PyYAML>=6.0", file=sys.stderr)
        return 1

    try:
        with open(config_path) as f:
            config = yaml.safe_load(f)
    except OSError as e:
        print(f"配置文件读取失败: {e}", file=sys.stderr)
        return 1
    except yaml.YAMLError as e:
        print(f"YAML 解析失败: {e}", file=sys.stderr)
        return 1

    if not isinstance(config, dict):
        print("配置文件为空或不是有效的 YAML 映射", file=sys.stderr)
        return 1

    sender_cfg = config.get("sender", {})
    if not isinstance(sender_cfg, dict):
        print("sender 配置必须是映射", file=sys.stderr)
        return 1
    proto = sender_cfg.get("proto", "mqtt")
    try:
        if proto == "mqtt":
            host, port = parse_host_port(str(sender_cfg.get("broker", "127.0.0.1:1883")), default_port=1883)
            sender = MqttxSender(
                host=host, port=port,
                username=str(sender_cfg.get("username", "")),
                password=str(sender_cfg.get("password", "")),
                topic_template=str(sender_cfg.get("topic", "sl651/{station_addr}/uplink")),
            )
        else:
            host, port = parse_host_port(str(sender_cfg.get("target", "127.0.0.1:5001")), default_port=5001)
            sender = TcpSender(host=host, port=port, reconnect=True)
    except ValueError as e:
        print(f"sender 配置错误: {e}", file=sys.stderr)
        return 1

    stations_cfg = config.get("stations", [])
    if not isinstance(stations_cfg, list):
        print("stations 配置必须是列表", file=sys.stderr)
        return 1

    engine = SimulatorEngine(sender)
    for idx, sc in enumerate(stations_cfg):
        if not isinstance(sc, dict):
            print(f"stations[{idx}] 必须是映射", file=sys.stderr)
            return 1
        stype = sc.get("type", "water_level")
        if stype not in STATION_MAP:
            print(f"stations[{idx}] 未知站点类型: {stype!r}（可选: {list(STATION_MAP)}）", file=sys.stderr)
            return 1
        cls = STATION_MAP[stype]
        kwargs = {"station_addr": str(sc.get("addr", "1234567890"))}
        if stype == "water_level":
            kwargs["base_level"] = sc.get("base_level", 5.0)

        try:
            _validate_addr(kwargs["station_addr"])
            interval = sc.get("interval", 300)
            _validate_interval(interval)
            function_code = _validate_function_code(sc.get("function_code", 0x32))
            alert_threshold = _validate_alert_threshold(sc.get("alert_threshold", 0.05))
            center = _validate_center(sc.get("center", 1))
            password = _validate_password(sc.get("password", 0))
            station = cls(**kwargs)
        except (ValueError, TypeError) as e:
            print(f"stations[{idx}] 配置错误: {e}", file=sys.stderr)
            return 1
        station_type = STATION_TYPE_MAP[stype]
        try:
            engine.add_station(
                station,
                center_addr=center,
                password=password,
                station_type=station_type,
                interval=interval,
                function_code=function_code,
                enable_alert=sc.get("enable_alert", False),
                alert_threshold=alert_threshold,
            )
        except EncodeError as e:
            print(f"stations[{idx}] 配置错误: {e}", file=sys.stderr)
            return 1

    try:
        engine.start()
    except SendError as e:
        print(str(e), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
