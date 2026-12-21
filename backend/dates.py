"""Instructions v1.0, B12: one date format everywhere, "28 Sep 2027" (no leading zero, three-letter month)."""
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def date_text(day, year=True):
    """date -> "28 Sep 2027"; year=False -> "28 Sep"."""
    return f"{day.day} {MONTHS[day.month - 1]} {day.year}" if year else f"{day.day} {MONTHS[day.month - 1]}"


def weekday_date_text(day, year=True):
    """date -> "Tue 28 Sep 2027"."""
    return f"{WEEKDAYS[day.weekday()]} {date_text(day, year)}"
