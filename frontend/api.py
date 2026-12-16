"""Everything the app says to the Flask backend. No screen talks to the server directly."""
import time

import httpx

from config import API_URL


class ApiError(Exception):
    def __init__(self, message, code="error", status=0, retry_after=0):
        super().__init__(message)
        self.message, self.code, self.status = message, code, status
        self.retry_after = retry_after       # seconds to wait before signing in again (login lockout), else 0


class Api:
    def __init__(self, base=API_URL):
        self.base, self.token = base, None
        self.client = httpx.Client(timeout=8.0)
        self._cache = {}                     # short cache so many screen parts can share one request

    # ---- plumbing -------------------------------------------------------------
    def _call(self, method, path, body=None, params=None):
        headers = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            r = self.client.request(method, self.base + path, json=body, params=params, headers=headers)
        except httpx.HTTPError:
            raise ApiError("Can't reach the LineLift server. Is the backend running?", "offline")
        try:
            data = r.json()
        except ValueError:
            data = {}
        if r.status_code >= 400:
            err = data.get("error", {}) if isinstance(data, dict) else {}
            raise ApiError(err.get("message", "Something went wrong."), err.get("code", "error"), r.status_code,
                           err.get("retry_after") or 0)
        return data

    def _cached(self, key, loader, ttl=1.0):
        stamp, value = self._cache.get(key, (0, None))
        if time.monotonic() - stamp > ttl:
            value = loader()
            self._cache[key] = (time.monotonic(), value)
        return value

    def invalidate(self):
        self._cache.clear()

    # ---- accounts -------------------------------------------------------------
    def login(self, username, password):
        data = self._call("POST", "/auth/login", {"username": username, "password": password})
        self.token = data["token"]
        return data["user"]

    def register(self, username, name, password):
        """Creates the student account. It does NOT sign them in: they go back to the sign-in form and log in."""
        data = self._call("POST", "/auth/register", {"username": username, "name": name, "password": password})
        return data["user"]

    def logout(self):
        try:
            self._call("POST", "/auth/logout")
        finally:
            self.token = None
            self.invalidate()

    # ---- public ---------------------------------------------------------------
    def board(self):
        return self._cached("board", lambda: self._call("GET", "/board"))

    def calendar(self, year, month):
        return self._call("GET", "/calendar", params={"year": year, "month": month})

    def permissions(self):
        return self._call("GET", "/permissions")["permissions"]

    # ---- student --------------------------------------------------------------
    def my_ticket(self):
        return self._call("GET", "/tickets/mine")["ticket"]

    def get_number(self, office, service):
        return self._call("POST", "/tickets", {"office": office, "service": service})["ticket"]

    def cancel_number(self, ticket_id):
        return self._call("DELETE", f"/tickets/{ticket_id}")

    # ---- staff ----------------------------------------------------------------
    def office_queue(self, office_id):
        return self._cached(f"queue:{office_id}", lambda: self._call("GET", f"/offices/{office_id}/queue"))

    def call_next(self, office_id):
        return self._call("POST", f"/offices/{office_id}/call-next")["ticket"]

    def complete(self, office_id, result):
        return self._call("POST", f"/offices/{office_id}/complete", {"result": result})["ticket"]

    def walk_in(self, office_id, name, service):
        return self._call("POST", f"/offices/{office_id}/walk-in", {"name": name, "service": service})["ticket"]

    def office_appointments(self, office_id):
        return self._cached(f"appts:{office_id}",
                            lambda: self._call("GET", f"/offices/{office_id}/appointments")["appointments"])

    # ---- appointments (student) -------------------------------------------------
    def booking_days(self):
        return self._call("GET", "/booking/days")["days"]

    def slots(self, office_id, date_iso):
        return self._call("GET", f"/offices/{office_id}/slots", params={"date": date_iso})

    def book(self, office_id, date_iso, time_text, service):
        return self._call("POST", "/appointments", {"office": office_id, "date": date_iso, "time": time_text,
                                                    "service": service})["appointment"]

    def my_appointments(self):
        return self._call("GET", "/appointments/mine")["appointments"]

    def cancel_appointment(self, appointment_id):
        return self._call("DELETE", f"/appointments/{appointment_id}")

    def check_in(self, appointment_id):
        return self._call("POST", f"/appointments/{appointment_id}/check-in")

    # ---- admin ----------------------------------------------------------------
    def admin_offices(self):
        return self._call("GET", "/admin/offices")["offices"]


    def set_office(self, office_id, capacity, avg_minutes, slot_capacity, current_password):
        return self._call("PATCH", f"/admin/offices/{office_id}", {
            "capacity": capacity,
            "avg_minutes": avg_minutes,
            "slot_capacity": slot_capacity,
            "current_password": current_password,
        })

    def report(self):
        return self._call("GET", "/admin/report")

    def reset_today(self, current_password):
        return self._call("POST", "/admin/reset-today", {
            "current_password": current_password,
        })

    def users(self):
        return self._call("GET", "/admin/users")

    def create_user(self, username, name, password, role, office, current_password):
        body = {
            "username": username,
            "name": name,
            "password": password,
            "role": role,
            "current_password": current_password,
        }
        if role == "staff":
            body["office"] = office
        return self._call("POST", "/admin/users", body)

    def delete_user(self, username, current_password):
        return self._call("DELETE", f"/admin/users/{username}", {
            "current_password": current_password,
        })

    def add_closure(self, date_iso, name, current_password):
        return self._call("POST", "/admin/closures", {
            "date": date_iso,
            "name": name,
            "current_password": current_password,
        })

    def remove_closure(self, date_iso, current_password):
        return self._call("DELETE", f"/admin/closures/{date_iso}", {
            "current_password": current_password,
        })
