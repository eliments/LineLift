"""Everything the app says to the Flask backend. No screen talks to the server directly."""
import time

import httpx

from config import API_URL


class ApiError(Exception):
    def __init__(self, message, code="error", status=0):
        super().__init__(message)
        self.message, self.code, self.status = message, code, status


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
            raise ApiError(err.get("message", "Something went wrong."), err.get("code", "error"), r.status_code)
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
        data = self._call("POST", "/auth/register", {"username": username, "name": name, "password": password})
        self.token = data["token"]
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

    def walk_in(self, office_id, name):
        return self._call("POST", f"/offices/{office_id}/walk-in", {"name": name})["ticket"]

    # ---- admin ----------------------------------------------------------------
    def admin_offices(self):
        return self._call("GET", "/admin/offices")["offices"]

    def set_office(self, office_id, capacity, avg_minutes):
        return self._call("PATCH", f"/admin/offices/{office_id}", {"capacity": capacity, "avg_minutes": avg_minutes})

    def report(self):
        return self._call("GET", "/admin/report")

    def reset_today(self):
        return self._call("POST", "/admin/reset-today")

    def users(self):
        return self._call("GET", "/admin/users")

    def create_user(self, username, name, password, role, office):
        body = {"username": username, "name": name, "password": password, "role": role}
        if role == "staff":
            body["office"] = office
        return self._call("POST", "/admin/users", body)

    def delete_user(self, username):
        return self._call("DELETE", f"/admin/users/{username}")

    def add_closure(self, date_iso, name):
        return self._call("POST", "/admin/closures", {"date": date_iso, "name": name})

    def remove_closure(self, date_iso):
        return self._call("DELETE", f"/admin/closures/{date_iso}")
