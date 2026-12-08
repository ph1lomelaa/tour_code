"""
Даты тура: приводим к виду ДД.ММ.ГГГГ и считаем число дней.

Qamqor принимает даты только как «16.12.2026». Если отправить «16122026»,
он падает («Month '-1' out of range») и заявка не создаётся — так 08.12.2026
не ушли 43 паломника тура 09.12 ALA-MED.
"""
from __future__ import annotations

import re
from datetime import date, datetime
from typing import Optional, Tuple

DATE_FORMAT = "%d.%m.%Y"
# Тур дольше этого — почти наверняка опечатка в дате.
MAX_TOUR_DAYS = 60


class TourDateError(ValueError):
    """Дату тура не разобрать — отправлять такой тур нельзя."""


def _parse_one(raw: str, default_year: Optional[int]) -> Tuple[Optional[date], bool]:
    """Возвращает (дата, был_ли_год). None — не разобрать."""
    text = (raw or "").strip()
    if not text:
        return None, False

    digits_only = re.fullmatch(r"\d+", text)
    if digits_only:
        if len(text) == 8:  # 16122026
            day, month, year = text[:2], text[2:4], text[4:]
        elif len(text) == 6:  # 161226
            day, month, year = text[:2], text[2:4], text[4:]
        elif len(text) == 4:  # 1612
            day, month, year = text[:2], text[2:], ""
        else:
            return None, False
    else:
        parts = re.split(r"\s*[./\-\s]\s*", text)
        if len(parts) == 2:
            day, month, year = parts[0], parts[1], ""
        elif len(parts) == 3:
            day, month, year = parts
        else:
            return None, False
        if not (day.isdigit() and month.isdigit() and (year == "" or year.isdigit())):
            return None, False

    has_year = year != ""
    if not has_year:
        if default_year is None:
            return None, False
        year_num = default_year
    elif len(year) == 2:
        year_num = 2000 + int(year)
    elif len(year) == 4:
        year_num = int(year)
    else:
        return None, False

    try:
        return date(year_num, int(month), int(day)), has_year
    except ValueError:
        return None, False


def parse_tour_date(raw: str, default_year: Optional[int] = None) -> Optional[date]:
    parsed, _ = _parse_one(raw, default_year)
    return parsed


def normalize_tour_dates(
    date_start: str,
    date_end: str,
    *,
    today: Optional[date] = None,
) -> Tuple[str, str, int]:
    """
    Принимает 16.12.2026, 16/12/2026, 16-12-2026, 16122026, 16.12.26, 16.12.
    Возвращает ("ДД.ММ.ГГГГ", "ДД.ММ.ГГГГ", дни), дни считаются включительно,
    как в Google-таблицах: 09.12–16.12 = 8.
    Бросает TourDateError с понятным текстом, если даты не разобрать.
    """
    today = today or datetime.utcnow().date()
    start_raw = (date_start or "").strip()
    end_raw = (date_end or "").strip()

    if not start_raw or not end_raw:
        raise TourDateError(
            "Не указаны даты тура: нужны дата вылета и дата возврата в виде ДД.ММ.ГГГГ."
        )

    start, start_has_year = _parse_one(start_raw, None)
    end, end_has_year = _parse_one(end_raw, None)

    # Год можно не писать: берём его у второй даты или текущий.
    if start is None and not start_has_year:
        ref_year = end.year if end else today.year
        start, _ = _parse_one(start_raw, ref_year)
    if end is None and not end_has_year:
        ref_year = start.year if start else today.year
        end, _ = _parse_one(end_raw, ref_year)
        # Возврат в январе после вылета в декабре.
        if end and start and end < start and not _parse_one(end_raw, None)[1]:
            end, _ = _parse_one(end_raw, ref_year + 1)

    if start is None:
        raise TourDateError(
            f"Не удалось разобрать дату вылета «{start_raw}». Укажите её как ДД.ММ.ГГГГ, например 09.12.2026."
        )
    if end is None:
        raise TourDateError(
            f"Не удалось разобрать дату возврата «{end_raw}». Укажите её как ДД.ММ.ГГГГ, например 16.12.2026."
        )
    if end < start:
        raise TourDateError(
            f"Дата возврата {end.strftime(DATE_FORMAT)} раньше даты вылета {start.strftime(DATE_FORMAT)}."
        )

    days = (end - start).days + 1
    if days > MAX_TOUR_DAYS:
        raise TourDateError(
            f"Тур получается {days} дней ({start.strftime(DATE_FORMAT)}–{end.strftime(DATE_FORMAT)}). "
            "Проверьте даты."
        )

    return start.strftime(DATE_FORMAT), end.strftime(DATE_FORMAT), days
