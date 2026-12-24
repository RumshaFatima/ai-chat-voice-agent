"""GoHighLevel API v2. The token stays on the server."""

from datetime import datetime

import httpx

BASE = "https://services.leadconnectorhq.com"


class GHL:
    def __init__(self, settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http

    async def _call(self, method: str, path: str, **kwargs) -> dict:
        reply = await self.http.request(
            method,
            BASE + path,
            headers={"Authorization": f"Bearer {self.s.ghl_token}", "Version": "2021-07-28"},
            timeout=15,
            **kwargs,
        )
        reply.raise_for_status()
        return reply.json() if reply.content else {}

    async def save_contact(self, name: str, email: str | None, phone: str | None) -> str:
        body = {"locationId": self.s.ghl_location_id, "name": name, "source": "website-chatbot"}
        if email:
            body["email"] = email
        if phone:
            body["phone"] = phone
        data = await self._call("POST", "/contacts/upsert", json=body)
        return data["contact"]["id"]

    async def free_slots(self, start: datetime, end: datetime, timezone: str) -> list[str]:
        data = await self._call(
            "GET",
            f"/calendars/{self.s.ghl_calendar_id}/free-slots",
            params={
                "startDate": int(start.timestamp() * 1000),
                "endDate": int(end.timestamp() * 1000),
                "timezone": timezone,
            },
        )
        days = [value for value in data.values() if isinstance(value, dict)]
        return sorted(slot for day in days for slot in day.get("slots", []))

    async def book(self, contact_id: str, start: str) -> None:
        # Not retried on failure: a repeat could book the visitor twice.
        await self._call(
            "POST",
            "/calendars/events/appointments",
            json={
                "calendarId": self.s.ghl_calendar_id,
                "locationId": self.s.ghl_location_id,
                "contactId": contact_id,
                "startTime": start,
                "appointmentStatus": "confirmed",
            },
        )

    async def hand_off(self, contact_id: str, reason: str) -> None:
        await self._call("POST", f"/contacts/{contact_id}/notes", json={"body": reason})
        # A GHL workflow listens for this tag and emails the team.
        await self._call("POST", f"/contacts/{contact_id}/tags", json={"tags": ["needs-human"]})
