"""统一脱敏工具（CLI / Web 共用）。

规范依据：`CONTRACTS.md` INV-8「默认脱敏」——命令行与 Web 界面默认遮蔽
中心站/遥测站地址与密码，以及要素层中的密码、地址/信道类敏感载荷。
库 API（`DecodedMessage.to_dict()`）保持原始值，脱敏只在展示边界应用。
"""

from __future__ import annotations

import re
from typing import Any

# 敏感要素名关键字：密码类
SENSITIVE_KEYWORDS = ("密码", "口令", "PW", "pw")
# 地址/信道类要素名关键字（含 SL427 65H/A2H 主备信道、62H 转发站地址、50H 站点地址）
ADDRESS_KEYWORDS = ("站点地址", "站址", "转发站", "地址", "信道", "号码")

_HEX_VALUE_RE = re.compile(r"^[0-9A-Fa-f]{2,}$")
MASK = "****"


def _contains_any(name: str, keywords: tuple[str, ...]) -> bool:
    return any(k in name for k in keywords)


def is_sensitive_name(name: str) -> bool:
    """要素名是否属于密码/口令类敏感信息。"""
    return _contains_any(str(name), SENSITIVE_KEYWORDS)


def is_address_name(name: str) -> bool:
    """要素名是否属于地址/信道类（默认脱敏）。"""
    return _contains_any(str(name), ADDRESS_KEYWORDS)


def mask_center(value: Any) -> str:
    """中心站地址：1 字节 HEX，整体遮蔽（保留长度语义）。"""
    return "**"


def mask_station(value: Any) -> str:
    """遥测站地址：保留前 1 字节，其余遮蔽。"""
    text = str(value or "")
    if not text:
        return text
    return text[:2] + "********"


def mask_addr(value: Any) -> str:
    """SL427 地址域：保留方式标签，遮蔽行政区划/站址/编码。"""
    text = str(value or "")
    if not text:
        return text
    if text.startswith("方式1"):
        return "方式1 行政区划:****** 站址:**** (已脱敏)"
    if text.startswith("方式2"):
        return "方式2 站点编码:******** (已脱敏)"
    return "**"


def mask_element(name: str, value: Any, raw: Any) -> tuple[Any, Any]:
    """按要素名返回（脱敏后 value, 脱敏后 raw）。"""
    if is_sensitive_name(name) or is_address_name(name):
        return MASK, MASK
    return value, raw


def redact_elements(elements: list[dict]) -> list[dict]:
    """脱敏 `to_dict()` 风格的 elements 列表（CLI/Web JSON 输出）。"""
    out: list[dict] = []
    for el in elements:
        if not isinstance(el, dict):
            out.append(el)
            continue
        item = dict(el)
        name = str(item.get("name", ""))
        if is_sensitive_name(name) or is_address_name(name):
            item["value"] = MASK
            item["raw"] = MASK
        out.append(item)
    return out


def redact_message_dict(data: dict) -> dict:
    """脱敏 `DecodedMessage.to_dict()` 的顶层站址/密码与 elements 列表。"""
    out = dict(data or {})
    if "password" in out:
        out["password"] = MASK
    if out.get("center_addr"):
        out["center_addr"] = mask_center(out["center_addr"])
    if out.get("station_addr"):
        out["station_addr"] = mask_station(out["station_addr"])
    if out.get("addr"):
        out["addr"] = mask_addr(out["addr"])
    elements = out.get("elements")
    if isinstance(elements, list):
        out["elements"] = redact_elements(elements)
    return out
