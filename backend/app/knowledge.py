"""Small keyword search over Markdown files, so the starter runs without a database.

For production, swap this for embeddings and pgvector. See docs/ARCHITECTURE.md.
"""

import re
from pathlib import Path

COMMON = {"the", "and", "for", "you", "your", "are", "what", "how", "does", "with", "can", "our"}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]{3,}", text.lower()) if w not in COMMON}


class Knowledge:
    def __init__(self, folder: Path):
        text = "\n\n".join(p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.md")))
        self.chunks = [c.strip() for c in re.split(r"\n(?=#+ )", text) if c.strip()]

    async def search(self, question: str, limit: int = 3) -> list[str]:
        wanted = _words(question)
        scored = [(len(wanted & _words(chunk)), chunk) for chunk in self.chunks]
        best = sorted((s for s in scored if s[0]), key=lambda s: -s[0])
        return [chunk for _, chunk in best[:limit]]
