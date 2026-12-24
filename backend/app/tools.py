"""The only things the assistant can do. Chat and voice share this list."""

import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PHONE = re.compile(r"\+[1-9]\d{7,14}")


def _tool(tool: str, description: str, required: list[str] | None = None, /, **fields) -> dict:
    return {
        "name": tool,
        "description": description,
        "parametersJsonSchema": {
            "type": "object",
            "properties": {k: {"type": "string", "description": v} for k, v in fields.items()},
            "required": list(fields) if required is None else required,
        },
    }


TOOLS = [
    _tool("search_knowledge", "Find approved facts before answering.", question="The question"),
    _tool(
        "save_contact",
        "Save the visitor. Needs a name, plus an email or a phone.",
        ["name"],
        name="Full name",
        email="Email address",
        phone="Phone with country code, such as +15551234567",
    ),
    _tool("get_free_slots", "Open call times this week.", timezone="IANA name, like Asia/Karachi"),
    _tool(
        "book_call",
        "Book a time. Read it back first. Only call this after a clear yes.",
        start_time="A start time exactly as get_free_slots returned it",
        visitor_confirmation="The visitor's own words agreeing to this time",
    ),
    _tool("request_human", "Hand over to the team.", reason="Why they need a person"),
]


class ToolRunner:
    def __init__(self, ghl, knowledge):
        self.ghl = ghl
        self.knowledge = knowledge

    async def run(self, session, name: str, args: dict) -> dict:
        action = {
            "search_knowledge": self._search,
            "save_contact": self._contact,
            "get_free_slots": self._slots,
            "book_call": self._book,
            "request_human": self._human,
        }.get(name)
        if action is None:
            return {"error": "That tool does not exist."}
        try:
            return await action(session, args)
        except Exception:  # Never pass internal details to the model or the visitor.
            return {"error": "That didn't work. Offer to connect the visitor with the team."}

    async def _search(self, session, args):
        found = await self.knowledge.search(str(args.get("question", ""))[:500])
        return {"facts": found} if found else {"facts": [], "note": "Not found. Say you don't know."}

    async def _contact(self, session, args):
        name = str(args.get("name", "")).strip()[:100]
        email = str(args.get("email") or "").strip()
        phone = re.sub(r"[\s().-]", "", str(args.get("phone") or ""))
        if not name or not (email or phone):
            return {"error": "Ask for a name, plus an email or a phone number."}
        if email and not EMAIL.fullmatch(email):
            return {"error": "That email doesn't look right. Ask again."}
        if phone and not PHONE.fullmatch(phone):
            return {"error": "Ask for the phone number with its country code."}
        session.contact_id = await self.ghl.save_contact(name, email or None, phone or None)
        return {"saved": True}

    async def _slots(self, session, args):
        try:
            timezone = str(args.get("timezone", ""))
            ZoneInfo(timezone)
        except (ZoneInfoNotFoundError, ValueError):
            return {"error": "Ask which city the visitor is in."}
        now = datetime.now(UTC)
        slots = await self.ghl.free_slots(now + timedelta(hours=2), now + timedelta(days=7), timezone)
        session.offered = set(slots[:6])
        return {"slots": slots[:6]}

    async def _book(self, session, args):
        start = args.get("start_time")
        if not session.contact_id:
            return {"error": "Save the visitor's contact details first."}
        if start not in session.offered:  # The model can't invent a time.
            return {"error": "Pick a time from get_free_slots."}
        if not str(args.get("visitor_confirmation", "")).strip():
            return {"error": "Read the time back and wait for a yes."}
        session.offered = set()
        await self.ghl.book(session.contact_id, start)
        return {"booked": True, "start_time": start}

    async def _human(self, session, args):
        if not session.contact_id:
            return {"error": "Ask for a name and one way to reach them first."}
        await self.ghl.hand_off(session.contact_id, str(args.get("reason", ""))[:500])
        session.handed_off = True
        return {"handed_off": True}
