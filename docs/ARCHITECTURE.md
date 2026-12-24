# Architecture

How the full system is designed, and what to add to the starter to get there.

## A chat message

1. The widget sends the message with its session token.
2. The backend checks the token, the limits and the pause switch.
3. Gemini gets the system prompt, the conversation and the tool list.
4. If Gemini asks for a tool, the backend checks the input, runs it and returns the result.
5. The reply goes back to the visitor.

## A voice call

1. The browser asks the backend for a voice token.
2. The backend creates a one-use Gemini Live token. The prompt, voice and tools are fixed inside it.
3. The browser opens a WebSocket to Gemini and streams audio directly. This keeps the delay low.
4. When the voice model needs a tool, the browser passes the request to `/voice-tool`.
5. The backend runs the same checks as chat, so voice can't do anything chat can't.

## Decisions worth copying

| Decision | Why |
|---|---|
| A fixed tool list | The model can't take an action nobody planned |
| Server checks every input | Models make mistakes, and visitors test limits |
| Bookings need the visitor's yes | No surprise appointments |
| Bookings aren't retried | A repeat could book someone twice |
| "I don't know" is allowed | Better than a made-up price |
| Only a hash of the session token is stored | A leaked database can't be used to open chats |
| Contacts live in the CRM only | One place to update or delete personal data |

## From starter to production

| Add | With |
|---|---|
| Better search | Gemini embeddings and pgvector. Drop weak matches so the bot admits gaps |
| Saved chats | Postgres tables for conversations, messages and voice sessions |
| Rate limits | Counters in the database, per visitor |
| Spend control | Daily cap on chat and voice cost, with an alert before it's reached |
| Resilience | Retries for safe reads, and a pause after repeated failures |
| Privacy | Automatic deletion after a set period, and a way to delete one person's data |
| Monitoring | Error alerts that never include message text |
| Streaming | Show replies as they're written |

## How the work was split

1. **Plan.** Goals, visitor types, tools and limits in one document.
2. **Knowledge.** Approved answers, one topic per file.
3. **Backend.** Chat first, then booking, then voice.
4. **Widget.** Privacy notice before the first message, clear switch between text and voice.
5. **Testing.** Real questions, odd questions and attempts to break the rules.
