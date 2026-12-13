"""Which days offices are closed: weekends, holidays and admin-added closures."""
import calendar as pycal
from datetime import date, timedelta

# Philippine holidays for 2026 (verify against the official proclamations and your school calendar).
HOLIDAYS_2026 = [
    ("2026-01-01", "New Year's Day"), ("2026-02-17", "Chinese New Year"), ("2026-03-20", "Eid'l Fitr"),
    ("2026-04-02", "Maundy Thursday"), ("2026-04-03", "Good Friday"), ("2026-04-04", "Black Saturday"),
    ("2026-04-09", "Araw ng Kagitingan"), ("2026-05-01", "Labor Day"), ("2026-05-27", "Eid'l Adha"),
    ("2026-06-12", "Independence Day"), ("2026-08-21", "Ninoy Aquino Day"),
    ("2026-08-31", "National Heroes Day"), ("2026-11-01", "All Saints' Day"),
    ("2026-11-02", "All Souls' Day"), ("2026-11-30", "Bonifacio Day"),
    ("2026-12-08", "Feast of the Immaculate Conception"), ("2026-12-24", "Christmas Eve"),
    ("2026-12-25", "Christmas Day"), ("2026-12-30", "Rizal Day"), ("2026-12-31", "Last Day of the Year"),
]


def seed_closures(repo):
    if not repo.has_closures():
        for d, name in HOLIDAYS_2026:
            repo.add_closure(d, name)


def _reason(closures, d):
    if d.isoformat() in closures:
        return closures[d.isoformat()]
    return {5: "Saturday", 6: "Sunday"}.get(d.weekday())


def closed_reason(repo, d):
    """None when offices are open, otherwise why they are closed."""
    return _reason({c["date"]: c["name"] for c in repo.list_closures()}, d)


def next_open_day(repo, d):
    closures = {c["date"]: c["name"] for c in repo.list_closures()}
    d += timedelta(days=1)
    while _reason(closures, d):
        d += timedelta(days=1)
    return d


def today_status(repo, today):
    reason = closed_reason(repo, today)
    return {"date": today.isoformat(), "closed": reason is not None, "reason": reason,
            "next_open": next_open_day(repo, today).isoformat() if reason else None}


def month_view(repo, year, month):
    closures = {c["date"]: c["name"] for c in repo.list_closures()}
    days = []
    for n in range(1, pycal.monthrange(year, month)[1] + 1):
        d = date(year, month, n)
        reason = _reason(closures, d)
        days.append({"date": d.isoformat(), "day": n, "weekday": d.weekday(),
                     "closed": reason is not None, "reason": reason})
    holidays = [{"date": k, "name": v} for k, v in sorted(closures.items())
                if k.startswith(f"{year:04d}-{month:02d}-")]
    return {"year": year, "month": month, "days": days, "closures": holidays}
