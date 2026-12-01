"""SL651-2014 报文解码器（部分参考 njnrs 解析思路）。"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from . import constants as C
from .bcd import (
    bcd_bytes_to_int,
    bytes_to_hex,
    bytes_to_hex_compact,
)
from .crc import crc16
from .errors import DecodeError


@dataclass
class ElementValue:
    """单个要素解析结果。"""
    code: str
    name: str
    value: Any
    unit: str
    raw: str
    data_type: str = "BCD"
    byte_len: int = 0
    decimal: int = 0
    is_sub: bool = False

    @property
    def display_value(self) -> str:
        if isinstance(self.value, (int, float)):
            return f"{self.value:.{self.decimal}f} {self.unit}".strip()
        return f"{self.value} {self.unit}".strip()


@dataclass
class DecodedMessage:
    """SL651 报文解析结果。"""
    hex_input: str = ""
    center_addr: str = ""
    station_addr: str = ""
    password: str = ""
    function_code: int = 0
    function_name: str = ""
    direction: int = 0
    direction_label: str = ""
    body_length: int = 0
    serial: str = ""
    tx_time: str = ""
    tx_time_display: str = ""
    station_type: str = ""
    station_type_name: str = ""
    obs_time: str = ""
    obs_time_display: str = ""
    is_uniform: bool = False
    encoding: str = "BCD"
    crc_received: int = 0
    crc_calculated: int = 0
    crc_ok: bool = True
    elements: list[ElementValue] = field(default_factory=list)
    byte_map: str = ""
    byte_table: list[dict] = field(default_factory=list)
    raw_frame: bytes = b""
    frame_length: int = 0
    message_type: str = ""  # 从功能码推导的报文类型，如 "定时报"、"加报报"
    reassembled: bool = False  # 是否由 SYN 多包重组得到
    packet_count: int = 0      # 重组时的分包数
    warnings: list[str] = field(default_factory=list)  # 非致命解析告警（如定义符与规范不符）

    def to_dict(self) -> dict:
        return {
            "center_addr": self.center_addr,
            "station_addr": self.station_addr,
            "password": self.password,
            "function_code": f"0x{self.function_code:02X}",
            "function_name": self.function_name,
            "message_type": self.message_type,
            "direction": self.direction_label,
            "body_length": self.body_length,
            "serial": self.serial,
            "tx_time": self.tx_time_display,
            "station_type": self.station_type_name,
            "obs_time": self.obs_time_display,
            "encoding": self.encoding,
            "crc_ok": self.crc_ok,
            "crc_received": f"0x{self.crc_received:04X}",
            "crc_calculated": f"0x{self.crc_calculated:04X}",
            "elements": [
                {"code": el.code, "name": el.name, "value": el.display_value,
                 "unit": el.unit, "raw": el.raw, "data_type": el.data_type}
                for el in self.elements
            ],
            "frame_length": self.frame_length,
            "warnings": list(self.warnings),
        }


def _fmt_bcd_time_sec(hex_str: str) -> str:
    try:
        v = bcd_bytes_to_int(bytes.fromhex(hex_str))
        s = f"{v:012d}"
        return f"20{s[0:2]}-{s[2:4]}-{s[4:6]} {s[6:8]}:{s[8:10]}:{s[10:12]}"
    except (ValueError, IndexError):
        return hex_str


def _fmt_bcd_time_nosec(hex_str: str) -> str:
    try:
        v = bcd_bytes_to_int(bytes.fromhex(hex_str))
        s = f"{v:010d}"
        return f"20{s[0:2]}-{s[2:4]}-{s[4:6]} {s[6:8]}:{s[8:10]}"
    except (ValueError, IndexError):
        return hex_str


def _ascii_time_step_desc(code: str) -> str | None:
    """识别 ASCII 时间步长码 DRxnn（x=D/H/N，nn=取值范围，规约表C.2）。

    返回描述（含单位），非时间步长码返回 None。表 C.1 中标识符写作 DRxnn，
    实际报文中 x 为 D/H/N 之一。
    """
    c = code.upper()
    if c == "DRXNN":
        return "时间步长码"
    if len(c) == 5 and c.startswith("DR") and c[2] in ("D", "H", "N") and c[3:].isdigit():
        unit = {"D": "日", "H": "小时", "N": "分钟"}[c[2]]
        return f"时间步长码({unit})"
    return None


def _safe_bcd_val(hex_str: str, decimals: int, neg: bool,
                  allow_a_pad: bool = False) -> tuple[str, str]:
    """安全 BCD 解码，无效数据返回 '-'。负数时剥离 0xFF 前缀。

    allow_a_pad: 仅用于 40H~43H 配置帧的「目的地地址」类参数，允许最高半字节
    A 补齐（规约 6.6.3.3b）；其他要素路径保持拒绝。
    """
    c = hex_str.upper()
    if all(ch == "F" for ch in c) or (not c):
        return ("-", c)
    if neg:
        c = c[2:]  # strip FF prefix
    if not c:
        return ("-", c)
    if allow_a_pad and c[0] == "A":
        digits = c[1:]
        if digits and all(ch in "0123456789" for ch in digits):
            v = int(digits, 10)
            d = 10 ** decimals
            r = v / d
            if decimals == 0:
                return (int(r), hex_str.upper())
            return (r, hex_str.upper())
        return ("-", c)
    try:
        v = bcd_bytes_to_int(bytes.fromhex(c))
    except ValueError:
        return ("-", c)
    d = 10 ** decimals
    r = (-1 if neg else 1) * v / d
    if decimals == 0:
        return (int(r), hex_str.upper())
    return (r, hex_str.upper())


def _safe_hex_val(hex_str: str, decimals: int, neg: bool) -> tuple[str, str]:
    """安全 HEX 解码。

    注意：当前「全 F → '-'」会误伤合法 HEX 值 0xFF。目前 dt=="Hex" 仅
    F2/F3（特殊分支）与 80（实际走 BCD），无活跃路径；若未来新增真正走
    HEX 的要素，需区分「非法数据标记 FF」与「合法值 0xFF」。
    """
    c = hex_str.upper()
    if all(ch == "F" for ch in c) or (not c):
        return ("-", c)
    if neg:
        c = c[2:]
    if not c:
        return ("-", c)
    try:
        v = int(c, 16)
    except ValueError:
        return ("-", c)
    d = 10 ** decimals
    r = (-1 if neg else 1) * v / d
    if decimals == 0:
        return (int(r), hex_str.upper())
    return (r, hex_str.upper())


def _build_byte_map(bytes_list: list[int], direction: int, etx_pos: int, syn_pad: int = 0) -> str:
    f1_pos = 22 + syn_pad  # F1F1 站码标识（上行）
    f0_pos = 30 + syn_pad  # F0F0 观测时间标识（上行）
    lines = []
    for offset in range(0, len(bytes_list), 16):
        chunk = bytes_list[offset: offset + 16]
        parts = []
        for i, b in enumerate(chunk):
            h = f"{b:02X}"
            idx = offset + i
            if idx < 2:
                h = f"*{h}*"
            elif idx == 2:
                h = f"[{h}]"
            elif idx == 13 or idx == etx_pos:
                h = f"<{h}>"
            elif direction == 0 and idx in (f1_pos, f1_pos + 1, f0_pos, f0_pos + 1):
                h = f"<{h}>"
            elif idx > etx_pos:
                h = f"*{h}*"
            parts.append(h)
        lines.append(" ".join(parts))
    return "\n".join(lines)


def _build_byte_table(bytes_list: list[int], direction: int, etx_pos: int, syn_pad: int = 0) -> list[dict]:
    p = syn_pad  # SYN 多包帧正文字段整体后移 3 字节
    fields = [
        (0, 1, "帧起始符 7E7E"),
    ]
    if direction == 0:
        fields += [
            (2, 2, "中心站址"),
            (3, 7, "遥测站地址(5字节)"),
            (8, 9, "密码"),
            (10, 10, "功能码"),
            (11, 12, "报文标识(方向+长度)"),
            (13, 13, "STX(02)/SYN(16)"),
        ]
        if syn_pad:
            fields.append((14, 16, "SYN 多包(包总数/序列/包长)"))
        fields += [
            (14 + p, 15 + p, "流水号"),
            (16 + p, 21 + p, "发报时间(BCD 6B)"),
            (22 + p, 23 + p, "站码标识 F1F1"),
            (24 + p, 28 + p, "站码(5字节)"),
            (29 + p, 29 + p, "测站类别"),
            (30 + p, 31 + p, "观测时间标识 F0F0"),
            (32 + p, 36 + p, "观测时间(BCD 5B)"),
            (37 + p, etx_pos - 1, "水文要素数据"),
        ]
    else:
        fields += [
            (2, 6, "遥测站地址(5字节)"),
            (7, 7, "中心站址"),
            (8, 9, "密码"),
            (10, 10, "功能码"),
            (11, 12, "报文标识"),
            (13, 13, "STX(02)/SYN(16)"),
        ]
        if syn_pad:
            fields.append((14, 16, "SYN 多包(包总数/序列/包长)"))
        fields += [
            (14 + p, 15 + p, "流水号"),
            (16 + p, 21 + p, "发报时间(BCD 6B)"),
            (22 + p, etx_pos - 1, "响应数据"),
        ]
    fields.append((etx_pos, etx_pos, f"ETX({bytes_list[etx_pos]:02X})"))
    fields.append((etx_pos + 1, etx_pos + 2, "CRC16"))
    result = []
    for s, e, name in fields:
        s = min(s, len(bytes_list) - 1)
        e = min(e, len(bytes_list) - 1)
        if s > e:
            continue
        result.append({
            "offset": f"{s:02X}-{e:02X}",
            "hex": bytes_to_hex(bytes(bytes_list[s: e + 1])),
            "field": name,
        })
    return result


_ASCII_CASEFOLD = {k.casefold(): v for k, v in C.SL651_ASCII_ELEMENTS.items()}


def _lookup_ascii(code: str):
    """ASCII 标识符大小写无关查找（表键保留规约原样，如 pH）。"""
    return C.SL651_ASCII_ELEMENTS.get(code) or _ASCII_CASEFOLD.get(code.casefold())


class SL651Decoder:
    """SL651 报文解码器。"""

    def __init__(self) -> None:
        self._buf = b""
        # 多包重组缓存: key -> {seq: body_slice}
        self._pending: dict[tuple, dict[int, bytes]] = {}
        self._pending_meta: dict[tuple, dict] = {}
        # 状态机上限/超时（v1.4.0 审计 v2.5 M-3）
        self._pending_max_groups = 64
        self._pending_max_bytes = 8 * 1024 * 1024
        self._pending_ttl = 300.0
        self._buf_max = 256 * 1024
        # STX 帧 12 位长度；上/下行 SYN 分别 16 位/12 位；ASCII 12 位
        self._max_frame_bytes = max(
            C.BODY_OFFSET + 65535 + 3,
            C.ASCII_BODY_OFFSET + 4095 + 1 + C.ASCII_CRC_LEN,
        )
        # 错误通道：feed() 无法解析/丢弃的帧可观测（不改变返回值）
        self.errors: list[str] = []
        self.dropped_frames = 0

    def _record_error(self, message: str) -> None:
        self.dropped_frames += 1
        if len(self.errors) >= 100:
            self.errors.pop(0)
        self.errors.append(message)

    # ------------------------------------------------------------------
    # 流式解析 + 多包 (SYN/ETB) 重组
    # ------------------------------------------------------------------

    def feed(self, data: bytes) -> list[DecodedMessage]:
        """流式输入字节，返回本次可完整解析的报文（含多包重组结果）。

        支持跨次调用缓冲不完整帧；多包报文按 SYN 帧的「包总数/序列号」重组，
        以 ETB 表示后续还有包、ETX 表示最后一包（规约 6.3.2.5 / 表18/表22）。
        无法解析的帧/超限缓存写入 ``errors``，``dropped_frames`` 计数。
        """
        if not isinstance(data, (bytes, bytearray)):
            raise TypeError(f"feed() 需要 bytes，实际 {type(data).__name__}")
        self._buf += bytes(data)
        out: list[DecodedMessage] = []
        steps = 0
        while True:
            steps += 1
            if steps % 64 == 0:
                self._evict_pending()
            frame, consumed = self._extract_frame(self._buf)
            if consumed:
                self._buf = self._buf[consumed:]
            if frame is None:
                if consumed == 0:
                    if len(self._buf) > self._buf_max:
                        # 谎报长度/持续垃圾：丢弃 1 字节重同步，避免永久阻塞
                        self._buf = self._buf[1:]
                        self._record_error("流式缓冲超过上限，丢弃 1 字节重同步")
                        continue
                    break
                continue
            try:
                out.extend(self._handle_frame(frame))
            except DecodeError as e:
                self._record_error(f"丢弃 {len(frame)}B 无法解析帧: {e}")
                continue
        self._evict_pending()
        return out

    def reset(self) -> None:
        """清空流式缓冲、多包重组状态与错误记录。"""
        self._buf = b""
        self._pending.clear()
        self._pending_meta.clear()
        self.errors.clear()
        self.dropped_frames = 0

    def _extract_frame(self, buf: bytes) -> tuple[bytes | None, int]:
        """从缓冲提取一个完整帧。返回 (frame, consumed)。

        consumed 为应从缓冲移除的字节数；frame=None 且 consumed=0 表示数据不足需等待。
        支持 7E7E(二进制)、SOH SOH(旧双 SOH 方言)、单 SOH(新 ASCII) 三种起始。
        """
        n = len(buf)
        idx = -1
        is_ascii = False
        legacy = False
        i = 0
        while i < n:
            b = buf[i]
            if b == C.START_BYTE:
                if i + 1 >= n:
                    return None, i  # 末字节可能是 7E7E 前半，保留待续
                if buf[i + 1] == C.START_BYTE:
                    idx, is_ascii, legacy = i, False, False
                    break
            elif b == C.SOH:
                if i + 1 >= n:
                    return None, i
                if buf[i + 1] == C.SOH:
                    idx, is_ascii, legacy = i, False, True
                    break
                idx, is_ascii, legacy = i, True, False
                break
            i += 1
        if idx < 0:
            return None, n  # 无起始符，丢弃全部
        if idx > 0:
            return None, idx  # 丢弃前导垃圾

        if legacy:
            # 旧方言 0101：头部/长度域与二进制布局一致，仅起始符不同
            if n < C.BODY_OFFSET:
                return None, 0
            body_len = ((buf[11] & 0x0F) << 8) | buf[12]
            total = C.BODY_OFFSET + body_len + 3
        elif not is_ascii:
            if n < C.STX_OFFSET + 1:
                return None, 0
            if buf[C.STX_OFFSET] == C.SYN and not (buf[11] & 0x80):
                # 表22：上行 SYN 为 16 位纯长度
                body_len = (buf[11] << 8) | buf[12]
            else:
                # 表23 下行 SYN / STX：方向位 + 12 位长度
                body_len = ((buf[11] & 0x0F) << 8) | buf[12]
            total = C.BODY_OFFSET + body_len + 3
        else:
            if n < C.ASCII_STX_OFFSET + 1:
                return None, 0
            try:
                ident_raw = int(buf[19:23].decode("ascii"), 16)
            except (ValueError, UnicodeDecodeError):
                # 帧头损坏：跳到下一个起始符（不是每次只排空 1 字节）
                nxt = self._next_start(buf, 1)
                return None, nxt
            body_len = (((ident_raw >> 8) & 0x0F) << 8) | (ident_raw & 0xFF)
            total = C.ASCII_BODY_OFFSET + body_len + 1 + C.ASCII_CRC_LEN

        if total > self._max_frame_bytes or total < C.BODY_OFFSET + 3:
            return None, 1
        if n < total:
            nxt = self._find_valid_start(buf, 1)
            if nxt is not None:
                return None, nxt
            return None, 0
        return buf[:total], total

    def _find_valid_start(self, buf: bytes, start: int) -> int | None:
        """寻找后方一个完整合法帧的起始位置（用于谎报长度重同步）。"""
        n = len(buf)
        for i in range(max(1, start), n):
            is_bin = (buf[i] == C.START_BYTE and i + 1 < n
                      and buf[i + 1] == C.START_BYTE)
            is_legacy = (buf[i] == C.SOH and i + 1 < n
                         and buf[i + 1] == C.SOH)
            if is_bin or is_legacy:
                if i + C.STX_OFFSET >= n:
                    continue
                if (not is_legacy and buf[i + C.STX_OFFSET] == C.SYN
                        and not (buf[i + 11] & 0x80)):
                    body_len = (buf[i + 11] << 8) | buf[i + 12]
                else:
                    body_len = ((buf[i + 11] & 0x0F) << 8) | buf[i + 12]
                total = C.BODY_OFFSET + body_len + 3
                if i + total <= n and buf[i + total - 3] in (
                    C.ETX, C.ETB, C.EOT, C.ENQ, C.ACK, C.NAK, C.ESC):
                    return i
                continue
            if buf[i] == C.SOH and i + 1 < n and buf[i + 1] != C.SOH:
                if i + 23 > n:
                    continue
                try:
                    ident_raw = int(buf[i + 19:i + 23].decode("ascii"), 16)
                except (ValueError, UnicodeDecodeError):
                    continue
                body_len = (((ident_raw >> 8) & 0x0F) << 8) | (ident_raw & 0xFF)
                total = C.ASCII_BODY_OFFSET + body_len + 1 + C.ASCII_CRC_LEN
                if i + total <= n and buf[i + total - 5] == C.ETX:
                    return i
        return None

    @staticmethod
    def _next_start(buf: bytes, start: int = 0) -> int:
        """返回下一个潜在帧起始位置；没有则返回 len(buf)。"""
        for i in range(max(0, start), len(buf)):
            if buf[i] == C.START_BYTE or buf[i] == C.SOH:
                return i
        return len(buf)

    def _handle_frame(self, frame: bytes) -> list[DecodedMessage]:
        legacy = len(frame) > 1 and frame[0] == C.SOH and frame[1] == C.SOH
        if legacy:
            return [self.decode(frame)]
        is_ascii = frame[0] == C.SOH
        stx = frame[C.ASCII_STX_OFFSET] if is_ascii else frame[C.STX_OFFSET]
        if stx != C.SYN:
            return [self.decode(frame)]
        return self._handle_syn(frame, is_ascii)

    def _handle_syn(self, frame: bytes, is_ascii: bool) -> list[DecodedMessage]:
        """处理 SYN 多包帧：逐包 CRC 校验、缓存并按序重组，完整后合成单帧解码。"""
        if not is_ascii:
            center = frame[2]
            station = frame[3:8]
            pwd = frame[8:10]
            func = frame[10]
            if frame[11] & 0x80:
                # 表23 下行 SYN：方向位 + 12 位长度
                direction = 1
                body_len = ((frame[11] & 0x0F) << 8) | frame[12]
            else:
                # 表22 上行 SYN：16 位纯长度
                direction = 0
                body_len = (frame[11] << 8) | frame[12]
            etx = C.BODY_OFFSET + body_len
            pkt = frame[C.BODY_OFFSET:C.BODY_OFFSET + 3]
            total = (pkt[0] << 4) | (pkt[1] >> 4)
            seq = ((pkt[1] & 0x0F) << 8) | pkt[2]
            body_slice = frame[C.BODY_OFFSET + 3:etx]
            end_marker = frame[etx]
            recv_crc = (frame[-2] << 8) | frame[-1]
            calc_crc = crc16(frame[:-2])
        else:
            try:
                center = frame[1:3].decode("ascii")
                station = frame[3:13].decode("ascii")
                pwd = frame[13:17].decode("ascii")
                func = int(frame[17:19].decode("ascii"), 16)
                ident_raw = int(frame[19:23].decode("ascii"), 16)
                pkt = frame[C.ASCII_STX_OFFSET + 1:C.ASCII_STX_OFFSET + 7].decode("ascii")
            except (ValueError, UnicodeDecodeError):
                raise DecodeError("ASCII SYN 帧头解析失败")
            direction = (ident_raw >> 15) & 1
            body_len = (((ident_raw >> 8) & 0x0F) << 8) | (ident_raw & 0xFF)
            etx = C.ASCII_BODY_OFFSET + body_len
            try:
                total = int(pkt[0:3], 16)
                seq = int(pkt[3:6], 16)
            except ValueError:
                raise DecodeError(f"ASCII SYN 包头非 HEX: {pkt!r}")
            body_slice = frame[C.ASCII_STX_OFFSET + 7:etx]
            end_marker = frame[etx]
            try:
                recv_crc = int(frame[-4:].decode("ascii"), 16)
            except (ValueError, UnicodeDecodeError):
                raise DecodeError("ASCII SYN 帧 CRC 解析失败")
            calc_crc = crc16(frame[:-4])

        if calc_crc != recv_crc:
            raise DecodeError(
                f"SYN 包 CRC 校验失败: 接收=0x{recv_crc:04X}, 计算=0x{calc_crc:04X}"
            )
        if total <= 0 or not 1 <= seq <= total:
            raise DecodeError(f"SYN 包头非法: 总数={total}, 序号={seq}")

        key = (is_ascii, center, station, pwd, func, direction)
        now = time.monotonic()
        meta = self._pending_meta.get(key)
        if meta is not None and (
            meta["total"] != total or now - meta["updated"] > self._pending_ttl
        ):
            # 包总数变化/超时：视为新序列
            self._pending.pop(key, None)
            self._pending_meta.pop(key, None)
            meta = None
        if meta is None:
            meta = {
                "frame": frame, "total": total, "created": now, "updated": now,
                "warnings": [],
            }
            self._pending_meta[key] = meta
        else:
            meta["updated"] = now
        buf = self._pending.setdefault(key, {})

        # 同一个 seq 内容不同：重发序列与残留组交错，重置
        if seq in buf and buf[seq] != body_slice:
            meta["warnings"].append(f"seq={seq} 内容变化，重置该多包组")
            buf.clear()
            meta["frame"] = frame
        # seq==1 且缓存中已有不同的 seq=1：视为新报文（协议无报文 ID 的廉价重置启发）。
        # 注意：只有 seq=2 先到、seq=1 后到是合法的乱序，不能重置。
        if seq == 1 and 1 in buf and buf[1] != body_slice:
            buf.clear()
            meta["warnings"].append("收到新的 seq=1，重置未完成的多包组")
            meta["frame"] = frame
        buf[seq] = body_slice

        if seq < total and end_marker != C.ETB:
            meta["warnings"].append(
                f"seq={seq}/{total} 结束符为 0x{end_marker:02X}H（期望 ETB=0x17H）")
        if seq == total and end_marker != C.ETX:
            meta["warnings"].append(
                f"末包 seq={seq} 结束符为 0x{end_marker:02X}H（期望 ETX=0x03H）")

        if any(i not in buf for i in range(1, total + 1)):
            return []  # 等待其余包

        packets = [buf[i] for i in range(1, total + 1)]
        combined = b"".join(packets)
        first = meta["frame"]
        group_warnings = list(meta["warnings"])
        del self._pending[key]
        del self._pending_meta[key]
        msg = self._decode_reassembled(
            first, combined, is_ascii, packets, total, direction, group_warnings)
        return [msg]

    def _evict_pending(self) -> None:
        """按 TTL/组数/字节数淘汰最旧的多包缓存。"""
        now = time.monotonic()
        for key, meta in list(self._pending_meta.items()):
            if now - meta["updated"] > self._pending_ttl:
                self._pending.pop(key, None)
                self._pending_meta.pop(key, None)
                self._record_error("多包组超时淘汰")

        def total_bytes() -> int:
            return sum(sum(len(v) for v in buf.values()) for buf in self._pending.values())

        while self._pending and (
            len(self._pending) > self._pending_max_groups
            or total_bytes() > self._pending_max_bytes
        ):
            oldest = min(
                self._pending_meta,
                key=lambda k: (self._pending_meta[k]["created"],
                               self._pending_meta[k]["updated"]),
            )
            self._pending.pop(oldest, None)
            self._pending_meta.pop(oldest, None)
            self._record_error("多包缓存超过组数/字节上限，淘汰最旧组")

    def _decode_reassembled(
        self, first: bytes, combined: bytes, is_ascii: bool,
        packets: list[bytes], packet_count: int, direction: int,
        group_warnings: list[str],
    ) -> DecodedMessage:
        """直接把分片集合送进解析管线，不再构造受 12 位长度限制的合成帧。"""
        packet_hex = "".join(bytes_to_hex_compact(p) for p in packets)
        frame_len = sum(len(p) for p in packets)
        note = (
            f"多包重组（{packet_count} 包），各分包 CRC 已逐包校验；"
            "协议无报文 ID，存在混组残余风险"
        )
        if not is_ascii:
            hdr = bytes(first[:C.STX_OFFSET])
            pseudo = hdr + bytes([C.STX]) + combined + bytes([C.ETX]) + b"\x00\x00"
            msg = self._decode_binary(
                pseudo, list(pseudo), len(pseudo),
                logical_body_len=len(combined),
                direction_override=direction,
                crc_override=(0, 0),
                hex_input_override=packet_hex,
                raw_frame_override=b"",
                frame_length_override=frame_len,
                extra_warnings=[note],
            )
        else:
            hdr = bytearray(first[:C.ASCII_STX_OFFSET + 1])
            hdr[C.ASCII_STX_OFFSET] = C.STX
            pseudo = bytes(hdr) + combined + bytes([C.ETX]) + b"0000"
            msg = self._decode_new_ascii(
                pseudo, list(pseudo), len(pseudo),
                logical_body_len=len(combined),
                crc_override=(0, 0),
                hex_input_override=packet_hex,
                raw_frame_override=b"",
                frame_length_override=frame_len,
                extra_warnings=[note],
            )
        msg.reassembled = True
        msg.packet_count = packet_count
        if group_warnings:
            msg.warnings.extend(group_warnings)
        return msg

    def decode_hex(self, hex_str: str) -> DecodedMessage:
        cleaned = "".join(hex_str.split())
        if not cleaned:
            raise DecodeError("报文为空")
        if any(c not in "0123456789ABCDEFabcdef" for c in cleaned):
            raise DecodeError("报文包含非十六进制字符")
        if len(cleaned) % 2 != 0:
            raise DecodeError("报文长度不是偶数")
        if cleaned[:4].upper() not in ("7E7E", "0101") and cleaned[:2].upper() != "01":
            raise DecodeError("报文不是以 7E7E(HEX/BCD)、0101(旧ASCII) 或 01(ASCII) 开头")
        return self.decode(bytes.fromhex(cleaned))

    def decode(self, frame: bytes) -> DecodedMessage:
        if len(frame) < C.BODY_OFFSET + 4:
            raise DecodeError(f"报文太短: {len(frame)} 字节")
        if frame[0] == C.START_BYTE:
            if len(frame) < 2 or frame[1] != C.START_BYTE:
                raise DecodeError("报文起始符应为 7E7E")
        elif frame[0] != C.SOH:
            raise DecodeError(f"报文不是以 7E7E(HEX/BCD) 或 01(ASCII) 开头: {frame[0]:02X}H")

        bytes_list = list(frame)
        total = len(bytes_list)
        is_ascii = frame[0] == C.SOH
        is_new_ascii = is_ascii and len(frame) > 1 and frame[1] != C.SOH

        if is_new_ascii:
            return self._decode_new_ascii(frame, bytes_list, total)

        return self._decode_binary(frame, bytes_list, total)

    def _decode_new_ascii(
        self, frame: bytes, bytes_list: list[int], total: int,
        *, logical_body_len: int | None = None,
        crc_override: tuple[int, int] | None = None,
        hex_input_override: str | None = None,
        raw_frame_override: bytes | None = None,
        frame_length_override: int | None = None,
        extra_warnings: list[str] | None = None,
    ) -> DecodedMessage:
        if total < C.ASCII_STX_OFFSET + 1:
            raise DecodeError(f"ASCII 报文太短: {total} 字节")

        try:
            center = int(frame[1:3].decode("ascii"), 16)
            station_addr = frame[3:13].decode("ascii")
            station_raw = bytes.fromhex(station_addr)
            password = int(frame[13:17].decode("ascii"), 16)
            func = int(frame[17:19].decode("ascii"), 16)
            ident_raw = int(frame[19:23].decode("ascii"), 16)
        except (ValueError, UnicodeDecodeError) as e:
            raise DecodeError(f"ASCII 报文头部解析失败: {e}") from e
        ident_hi = (ident_raw >> 8) & 0xFF
        ident_lo = ident_raw & 0xFF
        direction = (ident_hi >> 7) & 1
        body_len = logical_body_len if logical_body_len is not None else (((ident_hi & 0x0F) << 8) | ident_lo)

        stx = frame[C.ASCII_STX_OFFSET]
        if stx not in (C.STX, C.SYN):
            raise DecodeError(f"ASCII 报文 STX 应为 02H，实际 {stx:02X}H")
        syn_total = 0
        syn_seq = 0
        if stx == C.SYN:
            try:
                pkt = frame[C.ASCII_STX_OFFSET + 1:C.ASCII_STX_OFFSET + 7].decode("ascii")
                syn_total = int(pkt[0:3], 16)
                syn_seq = int(pkt[3:6], 16)
            except (ValueError, UnicodeDecodeError):
                syn_total = 0
        syn_pad = C.ASCII_STX_OFFSET + 7 - C.ASCII_BODY_OFFSET if stx == C.SYN else 0

        serial_raw = 0
        tx_time_bytes = b""
        if syn_total <= 1:
            try:
                serial_raw = int(frame[C.ASCII_BODY_OFFSET + syn_pad:
                                        C.ASCII_BODY_OFFSET + syn_pad + 4].decode("ascii"), 16)
                tx_time_bytes = bytes.fromhex(
                    frame[C.ASCII_BODY_OFFSET + syn_pad + 4:
                          C.ASCII_BODY_OFFSET + syn_pad + 16].decode("ascii"))
            except (ValueError, UnicodeDecodeError) as e:
                raise DecodeError(f"ASCII 正文时间头解析失败: {e}") from e

        serial_hex_str = f"{serial_raw:04X}" if syn_total <= 1 else ""
        tx_hex_str = bytes_to_hex_compact(tx_time_bytes) if syn_total <= 1 else ""

        etx_pos = C.ASCII_BODY_OFFSET + body_len
        if etx_pos + C.ASCII_CRC_LEN >= total:
            raise DecodeError(f"ASCII 正文长度 {body_len} 与总长 {total} 不匹配")

        if frame[etx_pos] != C.ETX:
            raise DecodeError(f"ASCII 报文 ETX 应为 03H，实际 {frame[etx_pos]:02X}H")

        crc_data = bytes(frame[:etx_pos + 1])
        if crc_override is not None:
            recv_crc, calc_crc = crc_override
        else:
            calc_crc = crc16(crc_data)
            try:
                recv_crc = int(frame[etx_pos + 1:etx_pos + 1 + C.ASCII_CRC_LEN].decode("ascii"), 16)
            except (ValueError, UnicodeDecodeError) as e:
                raise DecodeError(f"ASCII 报文 CRC 字段解析失败: {e}") from e

        data_start = C.ASCII_DATA_OFFSET + syn_pad
        data_bytes = bytes(bytes_list[data_start:etx_pos])

        func_name = C.FUNC_MAP.get(func, f"未知(0x{func:02X})")
        is_uniform = func == 0x31
        encoding = "ASCII"
        direction_label = "上行（遥测站→中心站）" if direction == 0 else "下行（中心站→遥测站）"

        pwd_hex = f"{password:04X}"
        tx_display = _fmt_bcd_time_sec(tx_hex_str) if tx_hex_str else ""

        stn_type_hex = ""
        stn_type_name = ""
        obs_hex = ""
        obs_display = ""

        warnings: list[str] = []
        if syn_total > 1:
            # L-3：分包帧不解析正文，避免把截断元素当完整值
            elements = []
            obs_hex, obs_display, stn_type_hex, stn_type_name = "", "", "", ""
            warnings.append(
                f"SYN 分包帧（total={syn_total}, seq={syn_seq}），"
                "请使用 feed() 重组；单帧不解析正文")
        elif direction == 1:
            # 下行 ASCII 配置帧的附录D 参数解析尚未实现；宁可留空并告警，
            # 也不要把参数标识符套成附录C 要素（与二进制下行同一原则）。
            elements = []
            warnings.append("下行 ASCII 配置帧正文未展开（附录D 参数解析待补充）")
        else:
            elements = self._parse_ascii_elements(data_bytes)
            obs_hex, obs_display, stn_type_hex, stn_type_name = \
                self._extract_ascii_times(data_bytes)
        if extra_warnings:
            warnings.extend(extra_warnings)
        if syn_total <= 1 and data_bytes:
            tokens = data_bytes.decode("ascii", errors="replace").split()
            if (len(tokens) >= 3 and tokens[0].upper() == "ST"
                    and len(tokens[2]) == 2):
                try:
                    int(tokens[2], 16)
                except ValueError:
                    pass
                else:
                    warnings.append(
                        f"ASCII 分类码使用 2 字符 HEX（{tokens[2]}），"
                        "规约 6.6.2.3 要求 ASCII 字符；已兼容解析")

        byte_map = ""
        byte_table = []

        return DecodedMessage(
            hex_input=hex_input_override if hex_input_override is not None else bytes_to_hex_compact(frame),
            center_addr=f"{center:02X}",
            station_addr=station_addr,
            password=pwd_hex,
            function_code=func,
            function_name=func_name,
            message_type=func_name,
            direction=direction,
            direction_label=direction_label,
            body_length=body_len,
            serial=serial_hex_str,
            tx_time=tx_hex_str,
            tx_time_display=tx_display,
            station_type=stn_type_hex,
            station_type_name=stn_type_name,
            obs_time=obs_hex,
            obs_time_display=obs_display,
            is_uniform=is_uniform,
            encoding=encoding,
            crc_received=recv_crc,
            crc_calculated=calc_crc,
            crc_ok=calc_crc == recv_crc,
            elements=elements,
            byte_map=byte_map,
            byte_table=byte_table,
            raw_frame=raw_frame_override if raw_frame_override is not None else frame,
            frame_length=frame_length_override if frame_length_override is not None else total,
            warnings=warnings,
        )

    def _decode_binary(
        self, frame: bytes, bytes_list: list[int], total: int,
        *, logical_body_len: int | None = None,
        direction_override: int | None = None,
        crc_override: tuple[int, int] | None = None,
        hex_input_override: str | None = None,
        raw_frame_override: bytes | None = None,
        frame_length_override: int | None = None,
        extra_warnings: list[str] | None = None,
    ) -> DecodedMessage:
        is_ascii = frame[0] == C.SOH
        legacy = len(frame) > 1 and frame[0] == C.SOH and frame[1] == C.SOH
        ident_hi = bytes_list[11]
        ident_lo = bytes_list[12]
        stx = bytes_list[C.STX_OFFSET]
        if direction_override is not None:
            direction = direction_override
        elif stx == C.SYN and not legacy and not (ident_hi & 0x80):
            # 表22 上行 SYN：16 位纯长度，无方向位
            direction = 0
        else:
            direction = (ident_hi >> 7) & 1
        if logical_body_len is not None:
            body_len = logical_body_len
        elif stx == C.SYN and not legacy and not (ident_hi & 0x80):
            body_len = (ident_hi << 8) | ident_lo
        else:
            body_len = ((ident_hi & 0x0F) << 8) | ident_lo

        # 表11(上行): [7E7E][中心站址][遥测站址]; 表12(下行): [7E7E][遥测站址][中心站址]
        if direction == 0:
            center = bytes_list[2]
            station_raw = bytes_list[3:8]
        else:
            station_raw = bytes_list[2:7]
            center = bytes_list[7]
        pwd = bytes_list[8:10]
        func = bytes_list[10]

        if stx not in (C.STX, C.SYN):
            raise DecodeError(f"报文起始符应为 02H(STX) 或 16H(SYN)，实际 {stx:02X}H")

        syn_pad = 3 if stx == C.SYN else 0  # SYN 多包帧: 包总数(1B)+序列号(1B)+包长度(1B)
        syn_total = 0
        syn_seq = 0
        if syn_pad and len(bytes_list) >= C.BODY_OFFSET + 3:
            pkt = bytes_list[C.BODY_OFFSET:C.BODY_OFFSET + 3]
            syn_total = (pkt[0] << 4) | (pkt[1] >> 4)
            syn_seq = ((pkt[1] & 0x0F) << 8) | pkt[2]
        body_start = C.BODY_OFFSET + syn_pad
        serial = bytes_list[body_start: body_start + C.SERIAL_LEN]
        tx_time_bytes = bytes(bytes_list[body_start + C.SERIAL_LEN:
                                         body_start + C.SERIAL_LEN + C.TX_TIME_LEN])
        etx_pos = C.BODY_OFFSET + body_len

        if etx_pos + 2 >= total:
            raise DecodeError(f"正文长度 {body_len} 与总长 {total} 不匹配")

        crc_data = bytes(bytes_list[:etx_pos + 1])
        if crc_override is not None:
            recv_crc, calc_crc = crc_override
        else:
            calc_crc = crc16(crc_data)
            recv_crc = (bytes_list[etx_pos + 1] << 8) | bytes_list[etx_pos + 2]

        func_name = C.FUNC_MAP.get(func, f"未知(0x{func:02X})")
        is_uniform = func == 0x31
        encoding = "ASCII" if is_ascii else ("HEX" if is_uniform else "BCD")
        direction_label = "上行（遥测站→中心站）" if direction == 0 else "下行（中心站→遥测站）"

        stn_code = b""
        stn_type = 0
        stn_type_hex = ""
        stn_type_name = ""
        obs_time_bytes = b""

        if direction == 0 and not is_ascii:
            # 上行 HEX/BCD: 表11 结构 — 偏移22/30有 F1F1/F0F0 标识
            f1_pos = C.F1_OFFSET + syn_pad
            f0_pos = C.F0_OFFSET + syn_pad
            can_parse_stn = (
                f0_pos + 1 < etx_pos and
                bytes_list[f1_pos] == 0xF1 and bytes_list[f1_pos + 1] == 0xF1 and
                bytes_list[f0_pos] == 0xF0 and bytes_list[f0_pos + 1] == 0xF0
            )
            if can_parse_stn:
                stn_code = bytes(bytes_list[C.STN_CODE_OFFSET + syn_pad:C.STN_CODE_OFFSET + 5 + syn_pad])
                stn_type = bytes_list[C.STN_TYPE_OFFSET + syn_pad]
                stn_type_hex = f"{stn_type:02X}"
                stn_type_name = C.STATION_TYPE.get(stn_type, "未知")
                obs_time_bytes = bytes(bytes_list[C.OBS_TIME_OFFSET + syn_pad:
                                                    C.OBS_TIME_OFFSET + C.OBS_TIME_LEN + syn_pad])
                data_start = C.UPLINK_DATA_OFFSET + syn_pad
            else:
                stn_code = bytes(station_raw)
                data_start = body_start + C.SERIAL_LEN + C.TX_TIME_LEN
        elif is_ascii:
            stn_code = bytes(station_raw)
            data_start = body_start + C.SERIAL_LEN + C.TX_TIME_LEN
        else:
            stn_code = bytes(station_raw)
            obs_time_bytes = b""
            data_start = C.DOWNLINK_DATA_OFFSET + syn_pad

        station_addr = bytes_to_hex_compact(stn_code) if stn_code else ""
        obs_hex = bytes_to_hex_compact(obs_time_bytes) if obs_time_bytes else ""
        tx_hex = bytes_to_hex_compact(tx_time_bytes)
        pwd_hex = bytes_to_hex_compact(bytes(pwd))
        serial_hex = bytes_to_hex_compact(bytes(serial))

        obs_display = _fmt_bcd_time_nosec(obs_hex) if obs_hex else ""
        tx_display = _fmt_bcd_time_sec(tx_hex)

        warnings: list[str] = []
        data_bytes = bytes(bytes_list[data_start:etx_pos])
        if syn_total > 1:
            # L-3：分包帧不解析正文，避免把截断元素当完整值
            elements = []
            warnings.append(
                f"SYN 分包帧（total={syn_total}, seq={syn_seq}），"
                "请使用 feed() 重组；单帧不解析正文")
        elif is_ascii:
            if direction == 1:
                elements = []
                warnings.append("下行 ASCII 配置帧正文未展开（附录D 参数解析待补充）")
            else:
                elements = self._parse_ascii_elements(data_bytes)
        else:
            elements, warnings = self._parse_elements(
                data_bytes, func, direction=direction)
        if extra_warnings:
            warnings.extend(extra_warnings)

        byte_map = _build_byte_map(bytes_list, direction, etx_pos, syn_pad)
        byte_table = _build_byte_table(bytes_list, direction, etx_pos, syn_pad)

        return DecodedMessage(
            hex_input=hex_input_override if hex_input_override is not None else bytes_to_hex_compact(frame),
            center_addr=f"{center:02X}",
            station_addr=station_addr,
            password=pwd_hex,
            function_code=func,
            function_name=func_name,
            message_type=func_name,
            direction=direction,
            direction_label=direction_label,
            body_length=body_len,
            serial=serial_hex,
            tx_time=tx_hex,
            tx_time_display=tx_display,
            station_type=stn_type_hex,
            station_type_name=stn_type_name,
            obs_time=obs_hex,
            obs_time_display=obs_display,
            is_uniform=is_uniform,
            encoding=encoding,
            crc_received=recv_crc,
            crc_calculated=calc_crc,
            crc_ok=calc_crc == recv_crc,
            elements=elements,
            byte_map=byte_map,
            byte_table=byte_table,
            raw_frame=raw_frame_override if raw_frame_override is not None else frame,
            frame_length=frame_length_override if frame_length_override is not None else total,
            warnings=warnings,
        )

    def _parse_downlink_body(
        self, data: bytes, function_code: int
    ) -> tuple[list[ElementValue], list[str]]:
        """下行配置/查询帧正文：附录D 参数标识符与附录C 要素同一编码空间，
        必须用功能码区分命名空间，不能套用 SL651_ELEMENTS。"""
        warnings: list[str] = []
        hex_str = bytes_to_hex_compact(data).lower()
        elements: list[ElementValue] = []
        if not hex_str:
            return elements, warnings

        param_table = (C.SL651_PARAM_DEFS_D4
                       if function_code in (0x42, 0x43)
                       else C.SL651_PARAM_DEFS_D1)

        def _param_name(guide: int) -> str:
            key = f"{guide:02x}"
            name = C.SL651_PARAM_NAMES.get(key)
            if key in param_table:
                label = name or f"参数{key.upper()}"
                return f"{label}({param_table[key][0]}B)"
            return name or f"未知参数{key.upper()}"

        if function_code in (0x41, 0x43):
            pos = 0
            while pos + 4 <= len(hex_str):
                guide = int(hex_str[pos:pos + 2], 16)
                def_hex = hex_str[pos + 2:pos + 4]
                pos += 4
                elements.append(ElementValue(
                    code=f"{guide:02X}", name=_param_name(guide),
                    value=f"定义符 0x{def_hex.upper()}",
                    unit="", raw=def_hex.upper(), data_type="Hex"))
            if pos < len(hex_str):
                warnings.append("下行配置帧标识符长度不是 4 的整数倍，尾部字节忽略")
            return elements, warnings

        if function_code in (0x40, 0x42):
            pos = 0
            while pos + 4 <= len(hex_str):
                guide = int(hex_str[pos:pos + 2], 16)
                def_byte = int(hex_str[pos + 2:pos + 4], 16)
                d_len, d_dec = C.parse_def_byte(def_byte)
                pos += 4
                raw = hex_str[pos:pos + d_len * 2]
                pos += d_len * 2
                if len(raw) < d_len * 2:
                    warnings.append(
                        f"下行参数 {guide:02X}H 数据不足 {d_len}B，按现有字节展示")
                    pos = len(hex_str)
                text = raw.upper()
                value: str | int | float = text or "-"
                # 6.6.3.3b：40H~43H 目的地地址类参数允许 A 补齐 BCD
                if (text.startswith("A") and len(text) > 1
                        and all(ch in "0123456789" for ch in text[1:])):
                    v = int(text[1:], 10)
                    value = v / (10 ** d_dec) if d_dec else v
                    warnings.append(
                        f"参数 {guide:02X} 首半字节为 A，"
                        "按规约 6.6.3.3b A 补齐 BCD 解析")
                elements.append(ElementValue(
                    code=f"{guide:02X}", name=_param_name(guide),
                    value=value, unit="",
                    raw=text, data_type="Hex",
                    byte_len=d_len, decimal=d_dec))
            if pos < len(hex_str):
                warnings.append("下行参数正文尾部不足 4B（标识符不完整），已忽略")
            return elements, warnings

        if function_code == 0x3A:
            pos = 0
            while pos + 4 <= len(hex_str):
                guide = int(hex_str[pos:pos + 2], 16)
                def_hex = hex_str[pos + 2:pos + 4]
                pos += 4
                entry = C.SL651_ELEMENTS.get(f"{guide:02x}")
                name = entry[0] if entry else f"未知要素{guide:02X}"
                elements.append(ElementValue(
                    code=f"{guide:02X}", name=name,
                    value=f"定义符 0x{def_hex.upper()}",
                    unit="", raw=def_hex.upper(), data_type="Hex"))
            if pos < len(hex_str):
                warnings.append("3AH 标识符长度不是 4 的整数倍，尾部字节忽略")
            return elements, warnings

        if function_code in (0x47, 0x48):
            label = "初始化固态存储" if function_code == 0x47 else "恢复出厂设置"
            elements.append(ElementValue(
                code=hex_str[:2].upper(), name=label, value=hex_str.upper(),
                unit="", raw=hex_str.upper(), data_type="Hex"))
            return elements, warnings

        if function_code == 0x49:
            pos = 0
            for label in ("旧密码", "新密码"):
                if pos + 8 > len(hex_str):
                    break
                guide = hex_str[pos:pos + 2]
                def_hex = hex_str[pos + 2:pos + 4]
                if guide != "03" or def_hex != "10":
                    warnings.append(
                        f"49H {label}标识符为 {guide.upper()}{def_hex.upper()}H"
                        "（期望 03 10H），降级为原始摘要")
                    elements.append(ElementValue(
                        code="49", name=f"49H {label}原始数据",
                        value=hex_str[pos:].upper(),
                        unit="", raw=hex_str[pos:].upper(), data_type="Hex"))
                    pos = len(hex_str)
                    break
                raw = hex_str[pos + 4:pos + 8]
                elements.append(ElementValue(
                    code="03", name=label, value=f"0x{raw.upper()}",
                    unit="", raw=raw.upper(), data_type="Hex", byte_len=2))
                pos += 8
            if pos < len(hex_str):
                warnings.append("49H 正文长度不是 8B 整数倍，尾部字节未解析")
            return elements, warnings

        elements.append(ElementValue(
            code="", name="下行正文", value=hex_str.upper(),
            unit="", raw=hex_str.upper(), data_type="Hex"))
        return elements, warnings

    def _parse_elements(
        self, data: bytes, function_code: int = 0, direction: int = 0
    ) -> tuple[list[ElementValue], list[str]]:
        warnings: list[str] = []
        if not data:
            return [], warnings
        hex_str = bytes_to_hex_compact(data).lower()
        elements: list[ElementValue] = []
        pos = 0
        is_uniform = function_code == 0x31

        if direction == 1:
            return self._parse_downlink_body(data, function_code)
        if function_code == 0x49:
            # 表66：49H 上行响应 = F1F1 + 站码5B + 新密码(03 10 + 2B HEX)
            if hex_str.startswith("f1f1") and len(hex_str) >= 14 + 8:
                p = 14  # F1F1(2B) + 站码(5B)
                if hex_str[p:p + 4] == "0310":
                    raw = hex_str[p + 4:p + 8]
                    elements.append(ElementValue(
                        code="03", name="新密码", value=f"0x{raw.upper()}",
                        unit="", raw=raw.upper(), data_type="Hex", byte_len=2,
                    ))
                    return elements, warnings
                warnings.append(
                    "49H 响应新密码标识符非 03 10H，降级为原始摘要")
                elements.append(ElementValue(
                    code="49", name="49H 响应原始数据",
                    value=hex_str[p:].upper(), unit="",
                    raw=hex_str[p:].upper(), data_type="Hex"))
                return elements, warnings
        # A 补齐仅适用于 40H~43H 配置帧的目的地地址类参数（规约 6.6.3.3b）
        allow_a_pad = function_code in (0x40, 0x41, 0x42, 0x43)

        while pos + 2 <= len(hex_str):
            code = hex_str[pos:pos + 2]
            pos += 2

            if pos + 2 > len(hex_str):
                break
            def_hex = hex_str[pos:pos + 2]
            pos += 2
            def_byte = int(def_hex, 16)
            d_len, d_dec = C.parse_def_byte(def_byte)

            if code == "f2":
                # 人工置数报（0x35）：表C.1 注 c 规定标识符为 F2H 引导符 + 固定
                # 定义符 F2H，其后全部为 SL330 原编码载荷。兼容旧编码器（F2 后
                # 直接跟载荷）时把定义符位置的首字节归还给载荷并告警。
                if def_hex == "f2":
                    raw_hex = hex_str[pos:]
                else:
                    raw_hex = def_hex + hex_str[pos:]
                    warnings.append(
                        "F2H 人工置数定义符缺失或非 F2H，按旧口径将首字节计入载荷")
                pos = len(hex_str)
                n_bytes = len(raw_hex) // 2
                preview = raw_hex[:32].upper()
                if len(raw_hex) > 32:
                    preview += "..."
                elements.append(ElementValue(
                    code="F2", name="人工置数",
                    value=f"<人工置数数据 {n_bytes} 字节: {preview}>",
                    unit="", raw=raw_hex.upper(), data_type="Hex",
                    byte_len=n_bytes, decimal=0,
                ))
                break

            if code == "80":
                elements.append(self._parse_80(def_byte, hex_str, pos, d_len))
                pos += d_len * 2
                continue

            if code in ("f3", "fd"):
                # 表C.1 注 d/f：图片 F3H、批量流速 F6H 为固定定义符，标识符
                # 之后全是数据（长度通常 >32B，不能由 5 位定义符表达）。
                fixed = "f3" if code == "f3" else "f6"
                is_fixed = def_hex == fixed or (code == "fd" and def_hex == "fd")
                if code == "fd" and def_hex == "fd":
                    warnings.append(
                        "FDH 定义符为 FDH（规约表C.1 注 f 规定固定 F6H），"
                        "按固定标志兼容解析")
                if is_fixed:
                    raw_hex = hex_str[pos:]
                    pos = len(hex_str)
                else:
                    raw_hex = hex_str[pos:pos + d_len * 2]
                    pos += len(raw_hex)
                    warnings.append(
                        f"{code.upper()}H 定义符非固定值 {fixed.upper()}H，"
                        f"按声明长度 {d_len}B 解析；剩余数据继续按要素解析")
                n_bytes = len(raw_hex) // 2
                preview = raw_hex[:32].upper()
                if len(raw_hex) > 32:
                    preview += "..."
                if code == "f3":
                    name, label, unit = "图片信息", "图片数据", "KB"
                else:
                    name, label, unit = "流速批量数据", "流速批量数据", ""
                elements.append(ElementValue(
                    code=code.upper(), name=name,
                    value=f"<{label} {n_bytes} 字节: {preview}>",
                    unit=unit, raw=raw_hex.upper(), data_type="Hex",
                    byte_len=n_bytes, decimal=0,
                ))
                if is_fixed:
                    break
                continue

            if code == "f0" and def_hex == "f0":
                pos += 10  # F0F0信息组=标识(2B)+观测时间(5B), 已读2B标识, 跳5B
                continue
            if code == "f1" and def_hex == "f1":
                pos += 12
                continue
            if code in ("f0", "f1"):
                # F0/F1 引导符但定义符不匹配，报文已失同步，终止要素解析
                break

            is_cust = False
            f_len, f_dec = d_len, d_dec

            if code == "ff":
                if pos + 2 > len(hex_str):
                    break
                sub = def_hex
                next_def = hex_str[pos:pos + 2]
                pos += 2
                ndb = int(next_def, 16)
                f_len = (ndb >> 3) & 0x1F
                f_dec = ndb & 0x07
                code = "ff" + sub
                is_cust = True

            entry = C.SL651_CUSTOM.get(code[2:]) if is_cust else C.SL651_ELEMENTS.get(code)
            desc = entry[0] if entry else f"未知({code.upper()})"
            unit = entry[1] if entry else ""
            dt = entry[2] if entry else None

            # F4/F5~FC 数组长度按规范固定（附录C 表C.1），不信任定义符长度
            if dt in ("F4_ARRAY", "F5_ARRAY"):
                fixed_len = 12 if dt == "F4_ARRAY" else 24
                if f_len != fixed_len:
                    warnings.append(
                        f"要素 {code.upper()} 定义符声明 {f_len} 字节，"
                        f"按规范固定 {fixed_len} 字节解析"
                    )
                available = len(hex_str) - pos
                if available < fixed_len * 2:
                    warnings.append(
                        f"要素 {code.upper()} 数据不足规范 {fixed_len} 字节"
                        f"（仅 {available // 2} 字节），按现有数据解析"
                    )
                need_chars = min(fixed_len * 2, available)
                raw_hex = hex_str[pos:pos + need_chars]
                pos += need_chars
                if not raw_hex:
                    break
                elements.extend(self._make_element(
                    code, desc, unit, dt, raw_hex, fixed_len, f_dec, False, is_cust,
                    allow_a_pad=allow_a_pad,
                ))
                if is_uniform and fixed_len > 0:
                    self._consume_uniform_groups(
                        hex_str, pos, fixed_len, dt, code, desc, unit, f_dec,
                        elements, warnings,
                    )
                    pos = len(hex_str)
                continue

            need_chars = f_len * 2
            if pos + need_chars > len(hex_str):
                break
            raw_hex = hex_str[pos:pos + need_chars]
            pos += need_chars
            if not raw_hex:
                break

            # 0xFF 负数前缀仅适用 BCD 编码（规约 6.6.3.3），Hex 型数据的 0xFF 是合法字节
            is_neg = raw_hex[:2] == "ff" and f_len > 1 and dt != "Hex"
            made = self._make_element(
                code, desc, unit, dt, raw_hex, f_len, f_dec, is_neg, is_cust,
                allow_a_pad=allow_a_pad,
            )
            elements.extend(made)
            if (allow_a_pad and raw_hex[:1].upper() == "A" and dt is None
                    and any(e.value != "-" for e in made)):
                warnings.append(
                    f"要素 {code.upper()} 首半字节为 A，按规约 6.6.3.3b A 补齐 BCD 解析")
            if dt == "STATUS" and code == "45":
                try:
                    sv_status = int(raw_hex, 16)
                except ValueError:
                    pass
                else:
                    # 缺测填充（全 0xFF/0xAA）按 - 展示，不再附带“保留位非零”告警，
                    # 避免“已判定缺测却仍告警数据非法”的自相矛盾（audit v3.3）。
                    fill = (all(b == 0xFF for b in bytes.fromhex(raw_hex))
                            or all(b == 0xAA for b in bytes.fromhex(raw_hex)))
                    if not fill and sv_status >> 12:
                        warnings.append(
                            f"45H 状态保留位 BIT12~31 非零: 0x{sv_status >> 12:X}"
                        )

            # 均匀报：标识符组只出现一次，其后为重复数据组（§6.6.4.4 表30）。
            # 首组之后按固定组长度**无条件**消费，不使用“首字节像不像引导符”的启发式：
            # 该启发式会把合法的 0x38 电压后续组/负数 0xFF 前缀误判为新标识符（audit v3.3）。
            # 04H 为「时间步长码」，是均匀报中的单值参数（表30 第 6 项），
            # 其后的要素才是重复数据组；其余要素按单要素重复组解析（表30 仅支持
            # 单一重复要素，多重复要素结构留待 REQ 扩展并在余数字节告警）。
            if is_uniform and f_len > 0 and code != "04" and pos < len(hex_str):
                self._consume_uniform_groups(
                    hex_str, pos, f_len, dt, code, desc, unit, f_dec, elements, warnings,
                )
                pos = len(hex_str)

        return elements, warnings

    @staticmethod
    def _consume_uniform_groups(
        hex_str: str, pos: int, f_len: int, dt: str | None,
        code: str, desc: str, unit: str, f_dec: int,
        elements: list[ElementValue], warnings: list[str],
    ) -> None:
        """消费均匀报重复数据组（每组长度一致，无重复标识符）。

        每组独立判定负数（0xFF 前缀）——历史实现硬编码正数，导致第 2 组起负值失效。
        """
        consumed = 0
        while pos + f_len * 2 <= len(hex_str):
            raw = hex_str[pos:pos + f_len * 2]
            pos += f_len * 2
            consumed += 1
            if dt == "F4_ARRAY":
                elements.extend(SL651Decoder._parse_f4_array(raw, f_len, f_dec))
            elif dt == "F5_ARRAY":
                elements.extend(SL651Decoder._parse_f5_array(raw, f_len, code, f_dec))
            elif dt == "Hex":
                pv = _safe_hex_val(raw, f_dec, False)
                elements.append(ElementValue(
                    code=code.upper(), name=desc, value=pv[0],
                    unit=unit, raw=pv[1], data_type="Hex", byte_len=f_len, decimal=f_dec,
                ))
            else:
                is_neg = raw[:2].lower() == "ff" and f_len > 1
                pv = _safe_bcd_val(raw, f_dec, is_neg)
                elements.append(ElementValue(
                    code=code.upper(), name=desc, value=pv[0],
                    unit=unit, raw=pv[1], data_type="BCD", byte_len=f_len, decimal=f_dec,
                ))
        if consumed and pos < len(hex_str):
            warnings.append(
                f"均匀报重复数据余 {(len(hex_str) - pos) // 2} 字节不足一组"
                f"（{f_len}B/组），已忽略")

    @staticmethod
    def _make_element(
        code: str, desc: str, unit: str, dt: str | None, raw_hex: str,
        f_len: int, f_dec: int, is_neg: bool, is_cust: bool,
        allow_a_pad: bool = False,
    ) -> list[ElementValue]:
        if dt == "STATUS":
            return SL651Decoder._parse_status(raw_hex, f_len)
        if dt == "F4_ARRAY":
            return SL651Decoder._parse_f4_array(raw_hex, f_len, f_dec)
        if dt == "F5_ARRAY":
            return SL651Decoder._parse_f5_array(raw_hex, f_len, code, f_dec)
        if dt == "RAW":
            preview = raw_hex[:32].upper()
            if len(raw_hex) > 32:
                preview += "..."
            return [ElementValue(
                code=code.upper(), name=desc,
                value=f"<{desc} {f_len} 字节: {preview}>", unit="",
                raw=raw_hex.upper(), data_type="Hex", byte_len=f_len,
                decimal=f_dec, is_sub=is_cust,
            )]
        if dt == "Hex":
            if code == "f3":
                # 图片二进制不做数值化，显示字节数 + hex 预览
                preview = raw_hex[:32].upper()
                if len(raw_hex) > 32:
                    preview += "..."
                return [ElementValue(
                    code=code.upper(), name=desc,
                    value=f"<图片数据 {f_len} 字节: {preview}>", unit="",
                    raw=raw_hex.upper(), data_type="Hex", byte_len=f_len,
                    decimal=f_dec, is_sub=is_cust,
                )]
            pv = _safe_hex_val(raw_hex, f_dec, is_neg)
            return [ElementValue(
                code=code.upper(), name=desc, value=pv[0], unit=unit,
                raw=pv[1], data_type="Hex", byte_len=f_len, decimal=f_dec, is_sub=is_cust,
            )]
        pv = _safe_bcd_val(raw_hex, f_dec, is_neg, allow_a_pad=allow_a_pad)
        return [ElementValue(
            code=code.upper(), name=desc, value=pv[0], unit=unit,
            raw=pv[1], data_type="BCD", byte_len=f_len, decimal=f_dec, is_sub=is_cust,
        )]

    def _parse_ascii_elements(self, data: bytes) -> list[ElementValue]:
        """解析 ASCⅡ 编码正文（空格分隔的 ASCII 标识符和值）。"""
        if not data:
            return []
        elements: list[ElementValue] = []
        ascii_text = data.decode("ascii", errors="replace").strip()
        tokens = ascii_text.split()
        i = 0
        # Skip ST section: ST/F1F1 + stn_code + stn_type
        if i < len(tokens) and tokens[i].upper() in ("F1F1", "ST"):
            i += 3
        # Skip TT section: TT/F0F0 + obs_time
        if i < len(tokens) and tokens[i].upper() in ("F0F0", "TT"):
            i += 2

        while i + 1 < len(tokens):
            code = tokens[i]
            value_str = tokens[i + 1]
            ts_desc = _ascii_time_step_desc(code)
            if ts_desc is not None:
                entry = (ts_desc, "")
            else:
                entry = _lookup_ascii(code)

            if code.upper() in ("F1F1", "F0F0", "ST", "TT"):
                i += 1
                continue

            # 收集多值数组：检查后续 token 是否为纯数值
            values = [value_str]
            j = i + 2
            while j < len(tokens):
                nxt = tokens[j]
                nxt_entry = _lookup_ascii(nxt)
                if (nxt_entry or _ascii_time_step_desc(nxt) is not None
                        or nxt.upper() in ("F1F1", "F0F0", "ST", "TT")):
                    break
                try:
                    float(nxt)
                except ValueError:
                    break
                values.append(nxt)
                j += 1

            desc = entry[0] if entry else f"未知({code})"
            unit = entry[1] if entry else ""

            for vi, vs in enumerate(values):
                try:
                    if "." in vs or vs.startswith("-"):
                        val = float(vs)
                        decimals = len(vs.split(".")[1]) if "." in vs else 0
                    else:
                        val = int(vs)
                        decimals = 0
                except ValueError:
                    val = vs
                    decimals = 0

                label = desc if vi == 0 else f"{desc}[{vi}]"
                elements.append(ElementValue(
                    code=code, name=label, value=val, unit=unit,
                    raw=vs, data_type="ASCII", decimal=decimals,
                ))
            i = j
        return elements

    def _extract_ascii_times(
        self, data: bytes
    ) -> tuple[str, str, str, str]:
        ascii_text = data.decode("ascii", errors="replace").strip()
        tokens = ascii_text.split()
        i = 0
        stn_type_hex = ""
        stn_type_name = ""
        obs_hex = ""
        obs_display = ""

        if i < len(tokens) and tokens[i].upper() in ("F1F1", "ST"):
            # tokens[i+1] = station code, tokens[i+2] = station type hex
            if i + 2 < len(tokens):
                stn_type_hex = tokens[i + 2]
                try:
                    if len(stn_type_hex) == 1:
                        # 规约 6.6.2.3：分类码用 ASCII 字符（如 K=0x4B）
                        stn_type = ord(stn_type_hex)
                    elif len(stn_type_hex) == 2:
                        # 兼容历史/厂商 2 字符 HEX 写法
                        stn_type = int(stn_type_hex, 16)
                    else:
                        stn_type = -1
                except ValueError:
                    stn_type = -1
                stn_type_name = C.STATION_TYPE.get(stn_type, "未知")
            i += 3

        if i < len(tokens) and tokens[i].upper() in ("F0F0", "TT"):
            if i + 1 < len(tokens):
                obs_time_str = tokens[i + 1]
                obs_hex = obs_time_str
                obs_display = _fmt_bcd_time_nosec(obs_time_str)

        return obs_hex, obs_display, stn_type_hex, stn_type_name

    @staticmethod
    def _parse_80(def_byte: int, hex_str: str, pos: int, d_len: int) -> ElementValue:
        d_dec = def_byte & 0x07
        need = d_len * 2
        if pos + need > len(hex_str):
            return ElementValue(code="80", name="4G信号强度", value="-", unit="dBm",
                                raw=hex_str[pos:pos + need].upper(), data_type="BCD")
        raw_hex = hex_str[pos:pos + need]
        pv = _safe_bcd_val(raw_hex, d_dec, False)
        return ElementValue(
            code="80", name="4G信号强度", value=pv[0], unit="dBm", raw=pv[1],
            data_type="BCD", byte_len=d_len, decimal=d_dec,
        )

    @staticmethod
    def _parse_status(raw_hex: str, f_len: int) -> list[ElementValue]:
        """解析 45H 状态报警。

        规约表58 定义 BIT0~BIT11（BIT12~31 保留），表60 规定遥测站状态数据为
        4 字节 HEX。本实现兼容 2B/4B 数据宽度，取低 12 位；4B 且保留位非零时
        追加一个可见的「保留位」要素，避免静默忽略。
        """
        c = raw_hex.upper()
        if c and (all(ch == "F" for ch in c) or all(ch == "A" for ch in c)):
            # 全 0xFF / 0xAA 缺测填充：不展开位图，降级为单个 '-' 要素
            return [ElementValue(code="45", name="状态报警", value="-", unit="",
                                 raw=c, data_type="STATUS", byte_len=f_len)]
        try:
            sv = int(raw_hex, 16)
        except ValueError:
            return [ElementValue(code="45", name="状态报警", value="-", unit="",
                                 raw=raw_hex.upper(), data_type="STATUS", byte_len=f_len)]
        elements = []
        for i in range(12):
            bit = (sv >> i) & 1
            desc = C.STATUS_BITS[i] if i < len(C.STATUS_BITS) else f"BIT{i}"
            val = C.STATUS_1[i] if bit else C.STATUS_0[i]
            elements.append(ElementValue(
                code=f"BIT{i}", name=desc, value=val, unit="",
                raw=raw_hex.upper(), data_type="STATUS", byte_len=f_len,
            ))
        return elements

    @staticmethod
    def _parse_f4_array(raw_hex: str, f_len: int, decimals: int = 1) -> list[ElementValue]:
        """F4H 5分钟时段雨量数组（规范固定 12 字节，分辨率 0.1mm）。

        decimals 仅用于兜底；规范附录C 表C.1 固定 1 位小数。
        """
        elements = []
        for i in range(min(f_len, 12)):
            if i * 2 + 2 > len(raw_hex):
                break
            bh = raw_hex[i * 2:i * 2 + 2]
            try:
                bv = int(bh, 16)
            except ValueError:
                val = "-"
            else:
                val = "-" if bv == 0xFF else f"{bv / 10:.1f}"
            elements.append(ElementValue(
                code="F4", name=f"第{i + 1}时段({i * 5}min)雨量",
                value=val, unit="mm", raw=bh.upper(),
                data_type="F4_ARRAY", byte_len=1, decimal=1,
            ))
        return elements

    @staticmethod
    def _parse_f5_array(
        raw_hex: str, f_len: int, code: str, decimals: int = 2
    ) -> list[ElementValue]:
        """F5H~FCH 5分钟间隔相对水位数组（规范固定 24 字节，分辨率 0.01m）。

        规范附录C 表C.1 固定 12 组 × 2 字节 / 0.01m，故不采用定义符低 3 位小数。
        """
        elements = []
        for i in range(0, min(f_len, 24), 2):
            if i * 2 + 4 > len(raw_hex):
                break
            pair = raw_hex[i * 2:i * 2 + 4]
            try:
                pv = int(pair, 16)
            except ValueError:
                val = "-"
            else:
                val = "-" if pv == 0xFFFF else f"{pv / 100:.2f}"
            elements.append(ElementValue(
                code=code.upper(), name=f"第{i // 2 + 1}时段({i // 2 * 5}min)水位",
                value=val, unit="m", raw=pair.upper(),
                data_type="F5_ARRAY", byte_len=2, decimal=2,
            ))
        return elements


def decode_hex(hex_str: str) -> DecodedMessage:
    return SL651Decoder().decode_hex(hex_str)


def decode(frame: bytes) -> DecodedMessage:
    return SL651Decoder().decode(frame)
