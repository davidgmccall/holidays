"""Explicit timezone conversions for application timestamps."""
from datetime import date, datetime, timezone


def utc_now():
    return datetime.now(timezone.utc)


def local_now():
    return utc_now().astimezone()


def utc_from_timestamp(value):
    return datetime.fromtimestamp(value, timezone.utc)


def calendar_date(value):
    """Normalize legacy date inputs, preserving their calendar day."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        value = value.strip()
        if value.count('/') == 1:
            month, day = map(int, value.split('/'))
            return date(2000, month, day)
    from dateutil import parser
    return parser.parse(value).date()
