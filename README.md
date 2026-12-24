# AI Chat and Voice Agent

A website assistant that answers questions, books calls and hands over to a person, by text or by voice. Every lead lands in GoHighLevel.

Led by **Rumsha Fatima**, Director Marketing at RepStack. The original was built together with Raeed Kashif and Aqsa.

## Watch the demo

https://github.com/user-attachments/assets/868262bc-d453-4643-abd9-1228869495ab

"Sara" running on RepStack's test site, with a made-up contact.

## What's in this repo

| | |
|---|---|
| [backend/](backend) | A working starter backend in Python, with tests |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How the full system is put together, and why |
| [workflows/](workflows) | The GoHighLevel handoff workflow |

> The starter was written for this repo, as an educational version of the same design. RepStack's production code stays private.

## How it works

```mermaid
flowchart LR
  W[Website widget<br/>chat and voice] -->|messages| B[Backend<br/>FastAPI]
  W <-->|live audio| V[Gemini Live]
  V -.->|tool request, via the browser| B
  B --> G[Gemini<br/>text model]
  B --> K[Knowledge search]
  B --> H[GoHighLevel<br/>contacts, calendar, tags]
  H --> T[Team email alert]
```

The browser never sees an API key. For voice it gets a one-use Gemini token that expires in minutes, with the prompt and tools already locked in.

## Tech stack

| Part | Full system | This starter |
|---|---|---|
| **Backend** | Python, FastAPI | Python, FastAPI |
| **Text model** | Gemini Flash family | Any Gemini text model |
| **Voice** | Gemini Live, over WebSocket | Token and tool endpoints |
| **Knowledge** | Gemini embeddings, Supabase Postgres, pgvector | Keyword search over Markdown |
| **Widget** | React, TypeScript, Vite, built with Lovable | Bring your own |
| **CRM** | GoHighLevel API v2 | GoHighLevel API v2 |
| **Bot check** | Cloudflare Turnstile | Cloudflare Turnstile |
| **Error alerts** | Sentry | Not included |

## APIs used

| API | What for |
|---|---|
| Gemini `generateContent` | Chat replies and tool calls |
| Gemini Live and `auth_tokens` | Real-time voice, with short-lived browser tokens |
| Gemini embeddings | Finding the right knowledge (full system) |
| GoHighLevel contacts | Saving the lead, notes and tags |
| GoHighLevel calendars | Free slots and bookings |
| Cloudflare Turnstile | Keeping bots out |

## What the assistant can do

It has five tools and nothing else. Chat and voice use the same list.

| Tool | Safety check |
|---|---|
| `search_knowledge` | Answers come from approved facts only |
| `save_contact` | Email and phone are checked first |
| `get_free_slots` | Real calendar times only |
| `book_call` | Needs a saved contact, a real slot and the visitor's yes |
| `request_human` | Tags the contact and stops the bot |

## Run it

You need Python 3.12 or newer.

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp env.example .env
```

Fill in `.env`, replace `knowledge/example.md` with your own facts, then:

```bash
python -m pytest
uvicorn app.main:app --reload --env-file .env
```

Open http://localhost:8000/docs to try it.

| Endpoint | Job |
|---|---|
| `POST /session` | Starts a chat and returns a session token |
| `POST /chat` | Sends a message and returns the reply |
| `POST /voice/session` | Returns the one-use voice token |
| `POST /voice-tool` | Runs a tool the voice model asked for |
| `GET /health` | Uptime check |

## Make it yours

Paste this into Claude with the repo:

```
Help me adapt this assistant to my business. Interview me first, up to
three questions at a time: what visitors ask, which answers are approved,
who gets the bookings, when a person should step in, and what the
assistant must never say. Then write my knowledge files and system
prompt. Don't invent facts. Mark gaps as unknown.
```

## Before you go live

- Use a test CRM account first.
- Tell visitors they're talking to an AI, and that voice may be transcribed.
- Set a spend cap in your Google account.
- Add rate limits and a database. The starter keeps sessions in memory.
- Check your privacy rules for storing chats.

## Handoff workflow

![GoHighLevel handoff workflow](workflows/voice-agent-handoff.png)

## Use it, and give credit

Free to use and change under the [MIT License](LICENSE). Please credit:

> Based on [AI Chat and Voice Agent](https://github.com/RumshaFatima/ai-chat-voice-agent) by Rumsha Fatima, Director Marketing at RepStack

The demo video and the RepStack name are not covered by the license.
