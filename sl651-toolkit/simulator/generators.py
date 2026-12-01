"""设备数据生成器。

模拟水位、雨量、墒情等遥测站的数据变化，生成符合物理规律的随机值。
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


@dataclass
class WaterLevelGenerator:
    """水位数据生成器。

    模拟水位在基准值附近做布朗运动 + 正弦日周期波动。
    """

    base_level: float = 5.0  # 基准水位 (m)
    amplitude: float = 0.5  # 波动幅度 (m)
    noise: float = 0.05  # 随机噪声幅度 (m)
    current: float = field(init=False)

    def __post_init__(self) -> None:
        self.current = self.base_level

    def next(self, tick: int = 0) -> float:
        """生成下一个水位值。tick 为时间步进。"""
        # 正弦日周期（24 小时 = 1440 分钟）
        daily = self.amplitude * 0.5 * math.sin(2 * math.pi * tick / 1440)
        # 布朗运动
        self.current += random.gauss(0, self.noise)
        # 回归基准
        self.current += (self.base_level - self.current) * 0.01
        value = self.base_level + daily + (self.current - self.base_level)
        return round(max(0, value), 3)


@dataclass
class RainGenerator:
    """雨量数据生成器。

    模拟降雨事件：大部分时间无雨，偶尔有降雨过程。
    """

    raining: bool = False
    rain_intensity: float = 0.0  # mm/min
    rain_remaining_minutes: int = 0  # 当前降雨过程剩余分钟
    daily_accum: float = 0.0  # 当前日累计（0x20 当前降水量）
    previous_day_accum: float = 0.0  # 上一日累计（0x1F 日降水量）
    hourly_accum: float = 0.0  # 小时累计
    total_accum: float = 0.0  # 不归零累计（0x26 降水量累计值，N(6,1)）
    last_hour_tick: int = -1
    last_day_tick: int = -1

    def next(self, tick: float, minutes: float = 1.0) -> tuple[float, float, float]:
        """生成 (日累计雨量, 小时雨量, 雨强)。

        tick 为从 0 开始的模拟分钟序号（可为小数）；minutes 为本次调用代表的
        模拟分钟数（默认 1，兼容旧调用），按 minutes 累计雨量/推进降雨过程，
        避免 300s 间隔被当成 1 分钟累计（v3.2 F-26）。
        """
        # 日重置（每 1440 分钟）
        if self.last_day_tick < 0:
            self.last_day_tick = tick
        if tick - self.last_day_tick >= 1440:
            self.previous_day_accum = self.daily_accum
            self.daily_accum = 0.0
            self.last_day_tick = tick

        # 小时重置
        if self.last_hour_tick < 0:
            self.last_hour_tick = tick
        if tick - self.last_hour_tick >= 60:
            self.hourly_accum = 0.0
            self.last_hour_tick = tick

        # 降雨状态机
        if not self.raining and random.random() < 0.05:
            self.raining = True
            self.rain_remaining_minutes = random.randint(10, 120)
            self.rain_intensity = random.uniform(0.05, 1.5)

        minutes = max(0.0, float(minutes))
        if self.raining:
            self.rain_remaining_minutes -= minutes
            if self.rain_remaining_minutes <= 0:
                # 降雨结束：强度必须归零，且不得再被扰动，否则会留下
                # 永远不归零的“幽灵降雨”在晴天持续累计（audit v3.3）。
                self.raining = False
                self.rain_intensity = 0.0
            else:
                # 强度小幅波动，幅度按分钟数开方缩放（近似随机游走）
                self.rain_intensity = max(
                    0.0,
                    self.rain_intensity + random.gauss(0, 0.05 * (minutes ** 0.5)),
                )

        increment = self.rain_intensity * minutes  # 本次调用累计的分钟雨量
        self.daily_accum += increment
        self.hourly_accum += increment
        self.total_accum += increment
        # 累计值上限 99999.9mm（N(6,1) 5 位整数+1 位小数），超出后归零（计数器翻转）
        if self.total_accum > 99999.9:
            self.total_accum = 0.0

        return (
            round(self.daily_accum, 1),
            round(self.hourly_accum, 1),
            round(self.rain_intensity, 2),
        )


@dataclass
class SoilMoistureGenerator:
    """墒情数据生成器。

    模拟多层土壤含水量和温度，含水量受降雨影响缓慢上升。
    """

    layers: list[float] = field(default_factory=lambda: [25.0, 28.0, 30.0, 32.0, 35.0, 38.0])
    temps: list[float] = field(default_factory=lambda: [22.0, 21.0, 20.0, 19.0, 18.0, 17.0])
    rain_influence: float = 0.0  # 降雨影响累积

    def add_rain(self, intensity: float) -> None:
        """注入降雨影响。"""
        self.rain_influence += intensity * 0.5

    def next(self, tick: int = 0) -> tuple[list[float], list[float]]:
        """返回 (各层含水量列表, 各层温度列表)。tick 为分钟序号。"""
        new_moisture = []
        for i, m in enumerate(self.layers):
            # 降雨影响逐层衰减
            influence = self.rain_influence * (0.8 ** i)
            # 缓慢回归
            target = 30.0 + i * 2
            m += (target - m) * 0.005 + influence * 0.01
            m += random.gauss(0, 0.1)
            m = max(0, min(60, m))
            new_moisture.append(round(m, 1))
        self.layers = new_moisture
        self.rain_influence *= 0.95  # 影响衰减

        new_temps = []
        for i, t in enumerate(self.temps):
            # 日周期目标温度（24h=1440min），围绕层基准值波动 + 均值回归，防漂移
            base = 22.0 - i
            target = base + 2 * math.sin(2 * math.pi * (tick % 1440) / 1440)
            t += (target - t) * 0.02 + random.gauss(0, 0.05)
            t = max(-30.0, min(60.0, t))
            new_temps.append(round(t, 1))
        self.temps = new_temps

        return new_moisture, new_temps


@dataclass
class VoltageGenerator:
    """电源电压生成器。"""

    base: float = 12.6
    noise: float = 0.1
    current: float = field(init=False)

    def __post_init__(self) -> None:
        self.current = self.base

    def next(self) -> float:
        self.current += random.gauss(0, self.noise)
        self.current += (self.base - self.current) * 0.1
        return round(self.current, 2)
