"""Daily report for admins: issued, served, no-shows, waits and peak hour."""
from collections import Counter


def _avg_minutes(seconds):
    return round(sum(seconds) / len(seconds) / 60, 1) if seconds else None


def daily_report(repo, day):
    rows = []
    for office in repo.list_offices():
        tickets = repo.list_tickets(day, office["id"])
        called = [t for t in tickets if t["called_at"]]
        done = [t for t in tickets if t["status"] == "done" and t["called_at"] and t["done_at"]]
        hours = Counter(t["created_at"].hour for t in tickets if t["status"] != "cancelled")
        peak = hours.most_common(1)[0][0] if hours else None
        rows.append({
            "office": office["id"], "name": office["name"],
            "issued": sum(1 for t in tickets if t["status"] != "cancelled"),
            "served": sum(1 for t in tickets if t["status"] == "done"),
            "no_shows": sum(1 for t in tickets if t["status"] == "no_show"),
            "cancelled": sum(1 for t in tickets if t["status"] == "cancelled"),
            "appointments": sum(1 for t in tickets if t.get("appointment_id") and t["status"] != "cancelled"),
            "avg_wait_minutes": _avg_minutes([(t["called_at"] - t["created_at"]).total_seconds() for t in called]),
            "avg_service_minutes": _avg_minutes([(t["done_at"] - t["called_at"]).total_seconds() for t in done]),
            "peak_hour": None if peak is None else f"{peak % 12 or 12} {'AM' if peak < 12 else 'PM'}",
        })
    return {"date": day, "offices": rows}
