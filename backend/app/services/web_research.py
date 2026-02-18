"""Web research service for knowledge gap fallback."""

from urllib.parse import quote_plus

import httpx


class WebResearchService:
    """Search public web snippets through DuckDuckGo instant answer API."""

    async def search(self, query: str, limit: int = 5) -> list[dict[str, str]]:
        q = query.strip()
        if not q:
            return []
        url = (
            "https://api.duckduckgo.com/"
            f"?q={quote_plus(q)}&format=json&no_html=1&no_redirect=1&skip_disambig=1"
        )
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            return []

        results: list[dict[str, str]] = []
        abstract_text = str(data.get("AbstractText") or "").strip()
        abstract_url = str(data.get("AbstractURL") or "").strip()
        heading = str(data.get("Heading") or "").strip() or q
        if abstract_text and abstract_url:
            results.append(
                {
                    "title": heading,
                    "url": abstract_url,
                    "snippet": abstract_text,
                }
            )

        related = data.get("RelatedTopics")
        if isinstance(related, list):
            for item in related:
                if len(results) >= limit:
                    break
                if not isinstance(item, dict):
                    continue
                topics = item.get("Topics")
                if isinstance(topics, list):
                    for nested in topics:
                        if len(results) >= limit:
                            break
                        parsed = self._parse_related_topic(nested)
                        if parsed:
                            results.append(parsed)
                    continue
                parsed = self._parse_related_topic(item)
                if parsed:
                    results.append(parsed)

        deduped: list[dict[str, str]] = []
        seen: set[str] = set()
        for item in results:
            key = item.get("url", "")
            if not key or key in seen:
                continue
            seen.add(key)
            deduped.append(item)
            if len(deduped) >= limit:
                break
        return deduped

    def _parse_related_topic(self, item: dict[str, object]) -> dict[str, str] | None:
        text = str(item.get("Text") or "").strip()
        first_url = str(item.get("FirstURL") or "").strip()
        if not text or not first_url:
            return None
        title = text.split(" - ", 1)[0].strip() or "Web source"
        return {"title": title, "url": first_url, "snippet": text}
