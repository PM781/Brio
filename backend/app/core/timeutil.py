from datetime import timedelta, timezone

# India has no daylight saving, so a fixed offset is exact (and needs no tz database on Windows).
IST = timezone(timedelta(hours=5, minutes=30))
