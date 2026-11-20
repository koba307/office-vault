from __future__ import annotations

import re
from typing import Any

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

_EMOJI_RANGES = (
    (0x1F1E6, 0x1F1FF),
    (0x1F300, 0x1F5FF),
    (0x1F600, 0x1F64F),
    (0x1F680, 0x1F6FF),
    (0x1F700, 0x1F77F),
    (0x1F780, 0x1F7FF),
    (0x1F800, 0x1F8FF),
    (0x1F900, 0x1F9FF),
    (0x1FA00, 0x1FA6F),
    (0x1FA70, 0x1FAFF),
    (0x2600, 0x26FF),
    (0x2700, 0x27BF),
)


def is_emoji_char(ch: str) -> bool:
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _EMOJI_RANGES)


def normalize_button_text(text: str | None) -> str:
    if not text:
        return ""
    out: list[str] = []
    seen_emoji = False
    for ch in str(text):
        if is_emoji_char(ch):
            if seen_emoji:
                continue
            seen_emoji = True
            out.append(ch)
        else:
            out.append(ch)
    return re.sub(r"\s+", " ", "".join(out)).strip()


def _char_width(ch: str) -> int:
    if is_emoji_char(ch):
        return 2
    cp = ord(ch)
    if cp in range(0x1100, 0x1160) or cp in range(0x2329, 0x232B) or cp in range(0x2E80, 0x3248) or cp in range(0x3300, 0x4DBF) or cp in range(0x4E00, 0xA4D0) or cp in range(0xAC00, 0xD7A4) or cp in range(0xF900, 0xFB00) or cp in range(0xFE10, 0xFE1A) or cp in range(0xFE30, 0xFE70) or cp in range(0xFF00, 0xFF61) or cp in range(0x1F000, 0x20000):
        return 2
    return 1


def _visual_width(text: str | None) -> int:
    return sum(_char_width(ch) for ch in str(text or ""))


def _style_for_text(text: str) -> str | None:
    t = (text or "").lower()
    danger = ("удалить", "отклонить", "purge", "удалить окончательно", "сбросить")
    success = ("подтвердить", "принять", "получить", "сохранить", "создать", "добавить", "зарегистрировать", "одобрить")
    primary = ("назад", "главное меню", "редактировать", "поиск", "импорт", "экспорт", "загрузить")
    if any(x in t for x in danger):
        return "danger"
    if any(x in t for x in success):
        return "success"
    if any(x in t for x in primary):
        return "primary"
    return None


def apply_button_styles(rows: list[list]) -> list[list]:
    for row in rows:
        for btn in row:
            style = _style_for_text(getattr(btn, "text", ""))
            if style and getattr(btn, "style", None) is None:
                try:
                    btn.style = style
                except Exception:  # noqa: BLE001, S110
                    pass
    return rows


_NAV_MARKERS = ("назад", "главное меню", "отмена", "отменить", "меню")


def _is_button_spec(obj: Any) -> bool:
    """True if obj describes a single button, not a row/container."""
    if isinstance(obj, InlineKeyboardButton):
        return True
    if isinstance(obj, dict):
        return any(k in obj for k in ("text", "label", "title", "name"))
    if isinstance(obj, str):
        return True
    if hasattr(obj, "text") and hasattr(obj, "callback_data"):
        return True
    if isinstance(obj, (list, tuple)):
        if len(obj) == 0:
            return False
        if len(obj) in (1, 2, 3) and isinstance(obj[0], str):
            if len(obj) == 1:
                return True
            if not isinstance(obj[1], (list, tuple, dict)):
                return True
        return False
    return False


def _flatten(rows_or_buttons: Any) -> list[Any]:
    flat: list[Any] = []
    if rows_or_buttons is None:
        return flat
    if isinstance(rows_or_buttons, (list, tuple)):
        for item in rows_or_buttons:
            if isinstance(item, (list, tuple)) and not _is_button_spec(item):
                flat.extend(_flatten(item))
            else:
                flat.append(item)
        return flat
    return [rows_or_buttons]


def _is_button_like(obj: Any) -> bool:
    return isinstance(obj, InlineKeyboardButton) or (hasattr(obj, "text") and hasattr(obj, "callback_data") and not isinstance(obj, (list, tuple, dict, str)))


def _to_button(item: Any) -> InlineKeyboardButton:
    if isinstance(item, InlineKeyboardButton):
        text = normalize_button_text(getattr(item, "text", None))
        if getattr(item, "text", None) != text:
            try:
                item.text = text
            except Exception:  # noqa: BLE001, S110
                pass
        return item
    if isinstance(item, dict):
        text = item.get("text") or item.get("label") or item.get("title") or item.get("name") or ""
        cb = item.get("callback_data") or item.get("callback") or item.get("data") or item.get("cb") or ""
        text = normalize_button_text(text)
        btn = InlineKeyboardButton(text=str(text), callback_data=str(cb))
        if item.get("style") is not None:
            try:
                btn.style = item["style"]
            except Exception:  # noqa: BLE001, S110
                pass
        return btn
    if isinstance(item, (tuple, list)):
        if len(item) == 0:
            text, cb = "", ""
        elif len(item) == 1:
            text, cb = item[0], ""
        else:
            text, cb = item[0], item[1]
        text = normalize_button_text(text)
        btn = InlineKeyboardButton(text=str(text), callback_data=str(cb) if cb is not None else "")
        return btn
    if isinstance(item, str):
        text = normalize_button_text(item)
        return InlineKeyboardButton(text=text, callback_data="")
    text = getattr(item, "text", None)
    cb = getattr(item, "callback_data", None)
    if cb is None:
        cb = getattr(item, "callback", None)
    if cb is None:
        cb = getattr(item, "data", None)
    text = normalize_button_text(text)
    btn = InlineKeyboardButton(text=str(text) if text is not None else "", callback_data=str(cb) if cb is not None else "")
    try:
        style = getattr(item, "style", None)
        if style is not None:
            btn.style = style
    except Exception:  # noqa: BLE001, S110
        pass
    return btn


def _normalize_buttons_input(buttons=None, *, texts=None, callback_data=None, callbacks=None, data=None, items=None, button_list=None, **_kwargs):
    if buttons is None:
        buttons = items if items is not None else button_list
    if texts is not None:
        cbs = callback_data
        if cbs is None:
            cbs = callbacks
        if cbs is None:
            cbs = data
        if cbs is None:
            cbs = [None] * (len(texts) if hasattr(texts, "__len__") else 0)
        pairs = []
        for i, t in enumerate(texts):
            cb = cbs[i] if isinstance(cbs, (list, tuple)) and i < len(cbs) else (cbs if not isinstance(cbs, (list, tuple)) else None)
            pairs.append((t, cb))
        buttons = pairs
    if buttons is None:
        return []
    if hasattr(buttons, "inline_keyboard"):
        buttons = buttons.inline_keyboard
    if isinstance(buttons, dict):
        for key in ("buttons", "items", "button_list", "rows", "keyboard"):
            if key in buttons:
                buttons = buttons[key]
                break
    return _flatten(buttons)


_KW_ALIASES = {
    "max_width": "max_row_width",
    "screen_width": "max_row_width",
    "width": "max_row_width",
    "row_width": "max_row_width",
    "max_width_units": "max_row_width",
    "max_per_row": "max_buttons_per_row",
    "max_buttons": "max_buttons_per_row",
    "buttons_per_row": "max_buttons_per_row",
    "max_row_buttons": "max_buttons_per_row",
    "long_text": "long_text_threshold",
    "long_text_limit": "long_text_threshold",
    "max_text_length": "long_text_threshold",
}


def _coerce_params(kwargs):
    out = {}
    for k, v in kwargs.items():
        key = _KW_ALIASES.get(k, k)
        out[key] = v
    for field in ("max_row_width", "max_buttons_per_row", "padding", "long_text_threshold"):
        if field in out:
            try:
                out[field] = int(out[field])
            except (TypeError, ValueError):
                pass
    return out


def _adaptive_layout(buttons_input, *, max_row_width=42, max_buttons_per_row=4, min_button_width=0, max_button_width=None, padding=2, gap=1, normalize=True, styles=True, nav_markers=None, long_text_threshold=24, **kwargs):
    kwargs = _coerce_params(kwargs)
    max_row_width = kwargs.get("max_row_width", max_row_width)
    max_buttons_per_row = kwargs.get("max_buttons_per_row", max_buttons_per_row)
    padding = kwargs.get("padding", padding)
    long_text_threshold = kwargs.get("long_text_threshold", long_text_threshold)
    if nav_markers is None:
        nav_markers = _NAV_MARKERS
    max_row_width = int(max_row_width)
    max_buttons_per_row = int(max_buttons_per_row)
    padding = int(padding)
    long_text_threshold = int(long_text_threshold)

    raw_buttons = _normalize_buttons_input(buttons_input, **kwargs)
    flat = []
    for item in raw_buttons:
        btn = item if isinstance(item, InlineKeyboardButton) else _to_button(item)
        if normalize and isinstance(btn, InlineKeyboardButton):
            text = normalize_button_text(getattr(btn, "text", None))
            if getattr(btn, "text", None) != text:
                try:
                    btn.text = text
                except Exception:  # noqa: BLE001, S110
                    pass
        flat.append(btn)

    result = []
    current = []
    current_max = 0

    def flush():
        nonlocal current, current_max
        if current:
            result.append(current)
            current = []
            current_max = 0

    for btn in flat:
        text = normalize_button_text(getattr(btn, "text", None)) if normalize else str(getattr(btn, "text", "") or "")
        if getattr(btn, "text", None) != text and normalize:
            try:
                btn.text = text
            except Exception:  # noqa: BLE001, S110
                pass
        low = (text or "").lower()
        if any(marker in low for marker in (nav_markers or ())):
            flush()
            result.append([btn])
            continue
        if len(text or "") > long_text_threshold:
            flush()
            result.append([btn])
            continue
        width = _visual_width(text) + padding
        if min_button_width:
            width = max(width, int(min_button_width))
        if max_button_width is not None:
            width = min(width, int(max_button_width))

        if not current:
            current.append(btn)
            current_max = width
            continue
        new_count = len(current) + 1
        new_max = max(current_max, width)
        if new_count <= max_buttons_per_row and new_count * new_max <= max_row_width:
            current.append(btn)
            current_max = new_max
        else:
            flush()
            current.append(btn)
            current_max = width
    flush()

    if styles:
        apply_button_styles(result)
    return result


def auto_layout(buttons, *, max_row_width=42, **kwargs):
    params = _coerce_params({"max_row_width": max_row_width, **kwargs})
    return _adaptive_layout(buttons, max_row_width=params.get("max_row_width", max_row_width), **{k: v for k, v in params.items() if k != "max_row_width"})


def smart_layout(rows, *args, **kwargs):
    if args:
        kwargs = {"max_row_width": args[0], **kwargs}
    params = _coerce_params(kwargs)
    flat = _flatten(rows)
    mw = params.get("max_row_width", 42)
    return _adaptive_layout(flat, max_row_width=mw, **{k: v for k, v in params.items() if k != "max_row_width"})


def build_adaptive_inline_keyboard(buttons=None, *, items=None, button_list=None, texts=None, callback_data=None, callbacks=None, data=None, max_row_width=42, max_buttons_per_row=4, min_button_width=0, max_button_width=None, padding=2, gap=1, normalize=True, styles=True, nav_markers=None, long_text_threshold=24, **kwargs):
    kwargs = _coerce_params(kwargs)
    max_row_width = kwargs.pop("max_row_width", max_row_width)
    max_buttons_per_row = kwargs.pop("max_buttons_per_row", max_buttons_per_row)
    padding = kwargs.pop("padding", padding)
    long_text_threshold = kwargs.pop("long_text_threshold", long_text_threshold)
    min_button_width = kwargs.pop("min_button_width", min_button_width)
    max_button_width = kwargs.pop("max_button_width", max_button_width)
    normalize = kwargs.pop("normalize", normalize)
    styles = kwargs.pop("styles", styles)
    nav_markers = kwargs.pop("nav_markers", nav_markers)
    gap = kwargs.pop("gap", gap)

    raw_buttons = _normalize_buttons_input(buttons, texts=texts, callback_data=callback_data, callbacks=callbacks, data=data, items=items, button_list=button_list, **kwargs)
    if not raw_buttons and isinstance(buttons, dict):
        raw_buttons = _normalize_buttons_input(buttons)

    rows = _adaptive_layout(raw_buttons, max_row_width=int(max_row_width), max_buttons_per_row=int(max_buttons_per_row), min_button_width=int(min_button_width) if min_button_width else 0, max_button_width=max_button_width, padding=int(padding), gap=int(gap), normalize=bool(normalize), styles=bool(styles), nav_markers=nav_markers, long_text_threshold=int(long_text_threshold), **kwargs)
    return InlineKeyboardMarkup(inline_keyboard=rows)


def build_adaptive_keyboard(*args, **kwargs):
    return build_adaptive_inline_keyboard(*args, **kwargs)


def adaptive_inline_keyboard(*args, **kwargs):
    return build_adaptive_inline_keyboard(*args, **kwargs)


def build_adaptive_layout(*args, **kwargs):
    res = build_adaptive_inline_keyboard(*args, **kwargs)
    return res.inline_keyboard
