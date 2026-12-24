"""Gemini: chat replies with tool calls, and one-use tokens for live voice."""

from datetime import UTC, datetime, timedelta

import httpx

BASE = "https://generativelanguage.googleapis.com/v1beta"
VOICE_SOCKET = (
    "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage."
    "v1beta.GenerativeService.BidiGenerateContentConstrained"
)


class Gemini:
    def __init__(self, settings, http: httpx.AsyncClient):
        self.s = settings
        self.http = http

    async def _post(self, url: str, body: dict) -> dict:
        reply = await self.http.post(
            url, json=body, headers={"x-goog-api-key": self.s.gemini_api_key}, timeout=30
        )
        reply.raise_for_status()
        return reply.json()

    async def generate(self, system: str, contents: list, tools: list) -> dict:
        """One model turn. Returns the model's content: text parts and tool calls."""
        data = await self._post(
            f"{BASE}/models/{self.s.text_model}:generateContent",
            {
                "systemInstruction": {"parts": [{"text": system}]},
                "contents": contents,
                "tools": [{"functionDeclarations": tools}],
                "generationConfig": {"maxOutputTokens": 1024},
            },
        )
        candidates = data.get("candidates") or [{}]
        return candidates[0].get("content") or {"role": "model", "parts": []}

    async def voice_token(self, system: str, tools: list) -> dict:
        """The browser gets this token, never the API key. Prompt and tools are locked in."""
        now = datetime.now(UTC)

        def stamp(moment):
            return moment.strftime("%Y-%m-%dT%H:%M:%SZ")

        data = await self._post(
            f"{BASE}/auth_tokens",
            {
                "uses": 1,
                "expireTime": stamp(now + timedelta(minutes=self.s.call_minutes)),
                "newSessionExpireTime": stamp(now + timedelta(minutes=1)),
                "bidiGenerateContentSetup": {
                    "model": f"models/{self.s.voice_model}",
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {
                                "prebuiltVoiceConfig": {"voiceName": self.s.voice_name}
                            }
                        },
                    },
                    "systemInstruction": {"parts": [{"text": system}]},
                    "tools": [{"functionDeclarations": tools}],
                    "inputAudioTranscription": {},
                    "outputAudioTranscription": {},
                },
            },
        )
        return {"token": data["name"], "websocket_url": VOICE_SOCKET}
