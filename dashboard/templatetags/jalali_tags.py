from django import template
import jdatetime

register = template.Library()

PERSIAN_MONTHS = [
    '', 'فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
    'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند'
]


@register.filter
def jalali_date(value, fmt='%Y/%m/%d'):
    if not value:
        return '-'
    try:
        if hasattr(value, 'date'):
            value = value.date()
        jd = jdatetime.date.fromgregorian(date=value)
        if fmt == 'human':
            return f'{jd.day} {PERSIAN_MONTHS[jd.month]} {jd.year}'
        return jd.strftime(fmt)
    except Exception:
        return str(value)


@register.filter
def duration_fmt(seconds):
    if seconds is None:
        return 'بدون محدودیت'
    try:
        seconds = int(seconds)
    except (TypeError, ValueError):
        return '00:00'
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return f'{h:02d}:{m:02d}:{s:02d}'
    return f'{m:02d}:{s:02d}'


@register.filter
def get_item(d, key):
    if isinstance(d, dict):
        return d.get(key)
    return None
