"""Hybrid retrieval over runbooks and human-confirmed past incidents: BM25 plus vectors."""

from __future__ import annotations

import hashlib
import math
import re
from collections import Counter
from collections.abc import Sequence
from itertools import pairwise
from pathlib import Path
from typing import Protocol

import httpx

from clustermedic.db.models import EMBEDDING_DIM, KbDocumentRow
from clustermedic.db.store import Store

_WORD = re.compile(r"[a-z0-9]+(?:\.[0-9]+)*")


def tokenize(text: str) -> list[str]:
    return _WORD.findall(text.lower().replace("_", " "))


class Embedder(Protocol):
    async def embed(self, text: str) -> list[float]: ...


class HashingEmbedder:
    """Feature hashing over words and word pairs. Needs no model, so CI and offline runs match.

    It captures word overlap, not meaning. Use ``EndpointEmbedder`` for semantic vectors.
    """

    async def embed(self, text: str) -> list[float]:
        words = tokenize(text)
        features = Counter([*words, *(f"{a} {b}" for a, b in pairwise(words))])
        vector = [0.0] * EMBEDDING_DIM
        for feature, count in features.items():
            digest = hashlib.blake2b(feature.encode(), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIM
            vector[index] += (1 + math.log(count)) * (1 if digest[4] & 1 else -1)
        norm = math.sqrt(sum(v * v for v in vector)) or 1.0
        return [v / norm for v in vector]


class EndpointEmbedder:
    """Any OpenAI-compatible /embeddings endpoint that returns 384 dimensions."""

    def __init__(self, base_url: str, model: str, client: httpx.AsyncClient) -> None:
        self.url = base_url.rstrip("/") + "/embeddings"
        self.model = model
        self.client = client

    async def embed(self, text: str) -> list[float]:
        response = await self.client.post(self.url, json={"model": self.model, "input": text}, timeout=10)
        response.raise_for_status()
        return [float(x) for x in response.json()["data"][0]["embedding"]]


def bm25(query: str, documents: Sequence[str], k1: float = 1.5, b: float = 0.75) -> list[float]:
    tokenized = [Counter(tokenize(d)) for d in documents]
    lengths = [sum(c.values()) for c in tokenized]
    average = sum(lengths) / len(lengths) if lengths else 1.0
    scores = [0.0] * len(documents)
    for term in set(tokenize(query)):
        containing = sum(1 for c in tokenized if term in c)
        if not containing:
            continue
        idf = math.log(1 + (len(documents) - containing + 0.5) / (containing + 0.5))
        for i, counts in enumerate(tokenized):
            tf = counts[term]
            scores[i] += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * lengths[i] / average))
    return scores


class KnowledgeBase:
    def __init__(self, store: Store, embedder: Embedder | None = None) -> None:
        self.store = store
        self.embedder = embedder or HashingEmbedder()

    async def add(self, doc_id: str, kind: str, text: str, metadata: dict[str, str]) -> None:
        await self.store.upsert_kb(
            KbDocumentRow(
                id=doc_id,
                kind=kind,
                text=text,
                embedding=await self.embedder.embed(text),
                metadata_json=metadata,
            )
        )

    async def load_runbooks(self, folder: Path) -> int:
        """One document per ``##`` section, so a citation points at something short."""
        count = 0
        for path in sorted(folder.glob("*.md")):  # noqa: ASYNC240 - runs once at start-up
            title, *sections = path.read_text(encoding="utf-8").split("\n## ")
            title = title.lstrip("# ").strip().split("\n")[0]
            for section in sections:
                heading, _, body = section.partition("\n")
                slug = heading.strip().lower().replace(" ", "-")
                text = f"{title} - {heading.strip()}: {' '.join(body.split())}"
                await self.add(f"{path.stem}#{slug}", "runbook", text, {"title": title})
                count += 1
        return count

    async def remember(self, incident_id: str, category: str, summary: str, fix: str, by: str) -> None:
        """Only called for a resolution that a person confirmed."""
        text = f"Past incident, confirmed cause {category}: {summary} Fix that worked: {fix}"
        await self.add(f"incident/{incident_id}", "incident", text, {"category": category, "confirmed_by": by})

    async def search(self, query: str, k: int = 4) -> list[KbDocumentRow]:
        """Reciprocal rank fusion of the keyword and the vector ranking."""
        documents = list(await self.store.kb_all())
        if not documents:
            return []
        keyword = bm25(query, [d.text for d in documents])
        by_keyword = sorted((i for i, s in enumerate(keyword) if s > 0), key=lambda i: -keyword[i])
        vector = await self.embedder.embed(query)
        if self.store.is_postgres:
            position = {d.id: i for i, d in enumerate(documents)}
            by_vector = [position[i] for i in await self.store.kb_nearest(vector, 20) if i in position]
        else:
            similarity = [sum(a * b for a, b in zip(vector, d.embedding, strict=True)) for d in documents]
            by_vector = sorted(range(len(documents)), key=lambda i: -similarity[i])[:20]
        fused: Counter[int] = Counter()
        for ranking in (by_keyword[:20], by_vector):
            for rank, i in enumerate(ranking):
                fused[i] += 1 / (60 + rank)  # type: ignore[assignment]
        return [documents[i] for i, _score in fused.most_common(k)]
