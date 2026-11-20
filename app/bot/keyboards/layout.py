from __future__ import annotations

import re

from aiogram.types import InlineKeyboardButton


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
    """Проверяет, является ли символ эмодзи (упрощённо, без ZWJ-последовательностей)."""
    cp = ord(ch)
    return any(lo <= cp <= hi for lo, hi in _EMOJI_RANGES)


def normalize_button_text(text: str | None) -> str:
    """Оставляет в подписи кнопки не более одного эмодзи.

    Лишние эмодзи удаляются, а повторяющиеся пробелы сворачиваются,
    чтобы подпись оставалась аккуратной.
    """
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


def _visual_width(text: str | None) -> int:
    """Приблизительная ширина подписи с учётом того, что эмодзи шире букв."""
    width = 0
    for ch in str(text or ""):
        width += 2 if is_emoji_char(ch) else 1
    return width


def auto_layout(
    buttons: list[InlineKeyboardButton],
    *,
    max_row_width: int = 42,
) -> list[list[InlineKeyboardButton]]:
    rows: list[list[InlineKeyboardButton]] = []
    current: list[InlineKeyboardButton] = []
    current_width = 0
    for button in buttons:
        text = normalize_button_text(getattr(button, "text", None))
        if getattr(button, "text", None) != text:
            try:
                button.text = text
            except Exception:  # noqa: BLE001
                pass
        width = _visual_width(text) + 2
        if current and current_width + width > max_row_width:
            rows.append(current)
            current = []
            current_width = 0
        current.append(button)
        current_width += width
    if current:
        rows.append(current)
    return apply_button_styles(rows)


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


def smart_layout(rows: list[list] | list) -> list[list]:
    """Автораскладка списка кнопок/рядов в несколько колонок.

    Принимает как список рядов (list[list[button]]), так и плоский список
    кнопок. Кнопки с короткими подписями группируются в ряды, длинные
    подписи получают отдельный ряд, чтобы текст был виден полностью.
    Навигационные кнопки («Назад», «Главное меню», «Отмена») всегда
    остаются на отдельных рядах.
    """
    flat: list = []
    for item in rows:
        if isinstance(item, list):
            flat.extend(item)
        else:
            flat.append(item)

    nav_markers = ("назад", "главное меню", "отмена", "отменить")
    result: list[list] = []
    current: list = []
    current_width = 0
    for btn in flat:
        text = normalize_button_text(getattr(btn, "text", None))
        if getattr(btn, "text", None) != text:
            try:
                btn.text = text
            except Exception:  # noqa: BLE001
                pass
        low = (text or "").lower()
        if any(marker in low for marker in nav_markers):
            if current:
                result.append(current)
                current = []
                current_width = 0
            result.append([btn])
            continue
        width = _visual_width(text) + 2
        # Длинные подписи всегда на отдельной строке.
        if len(text or "") > 24:
            if current:
                result.append(current)
                current = []
                current_width = 0
            result.append([btn])
            continue
        if current and current_width + width > 44:
            result.append(current)
            current = []
            current_width = 0
        current.append(btn)
        current_width += width
    if current:
        result.append(current)
    return apply_button_styles(result)
PY