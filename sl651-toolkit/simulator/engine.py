"""模拟器定时循环引擎。"""

from __future__ import annotations

import logging
import math
import threading
from datetime import datetime

from sl651 import SL651Encoder

from .base_station import BaseStation
from .sender import SendError, Sender

logger = logging.getLogger(__name__)


class StationRunner:
    """单个站点的运行配置。"""

    def __init__(
        self,
        station: BaseStation,
        encoder: SL651Encoder,
        sender: Sender,
        interval: float = 300.0,
        function_code: int = 0x32,
        enable_alert: bool = False,
        alert_threshold: float = 0.05,
    ):
        self.station = station
        self.encoder = encoder
        self.sender = sender
        self.interval = interval
        self.function_code = function_code
        self.enable_alert = enable_alert
        self.alert_threshold = alert_threshold
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._alert_active = False  # 加报状态，用于边沿触发（防止持续满足条件时每周期重复加报）
        self.fatal_error: Exception | None = None  # 子线程致命错误（供引擎汇总上报）

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            raise RuntimeError(f"站点 {self.station.station_addr} 已在运行，不可重复 start()")
        self._stop.clear()
        self.fatal_error = None
        self._thread = threading.Thread(
            target=self._run,
            name=f"sim-{self.station.station_addr}",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        logger.info("[%s] %s 启动, 间隔 %ds, 加报=%s",
                     self.station.station_addr, self.station.name, self.interval,
                     "开启" if self.enable_alert else "关闭")
        # 每次循环代表的模拟分钟数：interval/60（非整分钟按小数推进，避免 10s→6x、90s→0.67x）
        step_minutes = self.interval / 60.0 if self.interval > 0 else 1.0
        self.station.time_step_minutes = step_minutes
        while not self._stop.is_set():
            try:
                now = datetime.now()
                elements = self.station.generate_elements()
                frame = self.encoder.build_timing_frame(
                    elements, obs_time=now, function_code=self.function_code,
                )
                hex_msg = frame.hex().upper()
                ok = self.sender.send(hex_msg, self.station.station_addr)
                if ok:
                    logger.info("[%s] 已发送 %s 功能码=0x%02X (%dB)",
                                 self.station.station_addr,
                                 now.strftime("%H:%M:%S"),
                                 self.function_code,
                                 len(frame))

                if self.enable_alert:
                    # 边沿触发：仅在条件由不满足变为满足时加报一次
                    if hasattr(self.station, 'is_raining'):
                        raw_triggered = bool(self.station.is_raining)
                    elif hasattr(self.station, 'check_alert_trigger'):
                        raw_triggered = self.station.check_alert_trigger(self.alert_threshold)
                    else:
                        raw_triggered = False
                    triggered = raw_triggered and not self._alert_active
                    self._alert_active = raw_triggered

                    if triggered:
                        trigger = None
                        if hasattr(self.station, 'get_alert_trigger'):
                            trigger = self.station.get_alert_trigger()
                        alert_frame = self.encoder.build_alarm_frame(
                            elements, obs_time=now, trigger=trigger,
                        )
                        alert_hex = alert_frame.hex().upper()
                        ok_alert = self.sender.send(alert_hex, self.station.station_addr)
                        if ok_alert:
                            logger.info("[%s] 已发送加报 %s 功能码=0x33 (%dB)",
                                         self.station.station_addr,
                                         now.strftime("%H:%M:%S"),
                                         len(alert_frame))

                self.station.advance(step_minutes)
            except SendError as e:
                # 子线程致命错误写回 runner，由引擎汇总后让 CLI 非零退出
                self.fatal_error = e
                logger.error("[%s] 发送器致命错误，站点停止: %s", self.station.station_addr, e)
                break
            except Exception:
                logger.exception("[%s] 上报异常", self.station.station_addr)
            self._stop.wait(self.interval)


class SimulatorEngine:
    """模拟器引擎。"""

    def __init__(self, sender: Sender):
        self.sender = sender
        self.runners: list[StationRunner] = []
        self._stop_event = threading.Event()
        self._running = False
        self._lifecycle_lock = threading.Lock()

    def add_station(
        self,
        station: BaseStation,
        center_addr: int = 1,
        password: int = 0,
        station_type: int = 0,
        interval: float = 300.0,
        function_code: int = 0x32,
        enable_alert: bool = False,
        alert_threshold: float = 0.05,
    ) -> None:
        # interval 必须是有限正数：NaN 会让 int(nan) 抛错 → 子线程忙循环空转（audit v3.3）。
        if (isinstance(interval, bool) or not isinstance(interval, (int, float))
                or not math.isfinite(interval) or interval <= 0):
            raise ValueError(f"interval 必须为有限正数秒，当前: {interval!r}")
        encoder = SL651Encoder(
            center_addr=center_addr,
            station_addr=station.station_addr_hex,
            password=password,
            station_type=station_type or station.STATION_TYPE,
        )
        runner = StationRunner(
            station, encoder, self.sender, interval, function_code,
            enable_alert=enable_alert, alert_threshold=alert_threshold,
        )
        self.runners.append(runner)
        logger.info("已添加 %s 站点 %s", station.name, station.station_addr)

    def start(self) -> None:
        """启动所有站点并阻塞，直到 stop()/Ctrl+C/站点致命错误。

        生命周期契约（v3.2 F-27/F-28、audit v3.3）：
          - 可编程停止：stop() 置事件后 start() 在 ≤0.5s 内返回；
          - 拒绝二次 start()（避免双发）；
          - 站点子线程 SendError 会向上抛出，CLI 以非零退出码告警。
        """
        with self._lifecycle_lock:
            if self._running:
                raise RuntimeError("模拟器已在运行，不可重复 start()")
            if not self.runners:
                raise RuntimeError("没有站点，无法启动模拟器（请检查配置）")
            self._running = True
            self._stop_event.clear()
        for runner in self.runners:
            runner.start()
        logger.info("模拟器已启动，共 %d 个站点，按 Ctrl+C 停止", len(self.runners))
        try:
            while not self._stop_event.wait(0.5):
                fatal = next((r.fatal_error for r in self.runners if r.fatal_error), None)
                if fatal is not None:
                    raise SendError(f"站点发送器致命错误: {fatal}") from fatal
        except KeyboardInterrupt:
            logger.info("收到停止信号...")
        finally:
            self.stop()

    def stop(self) -> None:
        """停止所有站点并关闭发送器；幂等。"""
        self._stop_event.set()
        for runner in self.runners:
            runner.stop()
        for runner in self.runners:
            if runner._thread is not None:
                runner._thread.join(timeout=2)
        try:
            self.sender.close()
        except Exception:  # noqa: BLE001 - 关闭失败不应阻塞退出
            logger.exception("发送器关闭失败")
        with self._lifecycle_lock:
            self._running = False
