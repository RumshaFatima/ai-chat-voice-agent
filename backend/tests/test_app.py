import pytest
from fastapi.testclient import TestClient

from app import main

SLOT = "2030-01-07T10:00:00+05:00"


class FakeGHL:
    def __init__(self):
        self.booked, self.handoffs = [], []

    async def save_contact(self, name, email, phone):
        return "contact-1"

    async def free_slots(self, start, end, timezone):
        return [SLOT]

    async def book(self, contact_id, start):
        self.booked.append((contact_id, start))

    async def hand_off(self, contact_id, reason):
        self.handoffs.append(reason)


@pytest.fixture
def ghl(monkeypatch):
    fake = FakeGHL()
    monkeypatch.setattr(main.runner, "ghl", fake)
    return fake


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def auth(client):
    return {"X-Session-Token": client.post("/session", json={}).json()["session_token"]}


def use(client, auth, tool, /, **args):
    reply = client.post("/voice-tool", headers=auth, json={"name": tool, "args": args})
    return reply.json()["response"]


def test_unknown_session_is_refused(client):
    assert client.post("/chat", headers={"X-Session-Token": "x"}, json={"message": "hi"}).status_code == 401


def test_unknown_tool_is_refused(client, auth, ghl):
    assert "error" in use(client, auth, "delete_everything")


def test_booking_needs_contact_real_slot_and_yes(client, auth, ghl):
    yes = {"start_time": SLOT, "visitor_confirmation": "yes please"}
    assert "error" in use(client, auth, "book_call", **yes)
    assert "error" in use(client, auth, "save_contact", name="Sam", email="nope")
    assert use(client, auth, "save_contact", name="Sam", email="sam@example.com") == {"saved": True}
    assert "error" in use(client, auth, "book_call", **yes)
    assert use(client, auth, "get_free_slots", timezone="Asia/Karachi") == {"slots": [SLOT]}
    assert "error" in use(client, auth, "book_call", start_time=SLOT, visitor_confirmation="")
    assert use(client, auth, "book_call", **yes)["booked"]
    assert "error" in use(client, auth, "book_call", **yes)
    assert ghl.booked == [("contact-1", SLOT)]


def test_chat_runs_tool_then_answers(client, auth, monkeypatch):
    replies = iter([
        {"role": "model", "parts": [{"functionCall": {"id": "1", "name": "search_knowledge", "args": {"question": "opening hours"}}}]},
        {"role": "model", "parts": [{"text": "We're open 9 to 5."}]},
    ])
    seen = []

    async def fake(system, contents, tools):
        seen.append([dict(c) for c in contents])
        return next(replies)

    monkeypatch.setattr(main.gemini, "generate", fake)
    assert client.post("/chat", headers=auth, json={"message": "When are you open?"}).json() == {"reply": "We're open 9 to 5."}
    answer = seen[1][-1]["parts"][0]["functionResponse"]
    assert answer["id"] == "1" and "Opening hours" in answer["response"]["facts"][0]


def test_handoff_stops_the_bot(client, auth, ghl):
    use(client, auth, "save_contact", name="Sam", phone="+1 555 123 4567")
    assert use(client, auth, "request_human", reason="Pricing") == {"handed_off": True}
    assert "team" in client.post("/chat", headers=auth, json={"message": "hi"}).json()["reply"]
    assert ghl.handoffs == ["Pricing"]
