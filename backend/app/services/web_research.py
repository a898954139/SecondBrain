"""Web research service for knowledge gap fallback."""

import re
from urllib.parse import parse_qs, quote_plus, unquote, urlparse

import httpx
from lxml import html as lxml_html

from app.config import settings

try:
    from crawl4ai import AsyncWebCrawler
except Exception:  # pragma: no cover - optional dependency at runtime
    AsyncWebCrawler = None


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
                    "query_hint": q,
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
                        parsed = self._parse_related_topic(nested, query_hint=q)
                        if parsed:
                            results.append(parsed)
                    continue
                parsed = self._parse_related_topic(item, query_hint=q)
                if parsed:
                    results.append(parsed)
        if not results:
            results = await self._search_via_duckduckgo_html(q, limit=limit)
        if not results and "fts5" in q.lower():
            results = [
                {
                    "title": "SQLite FTS5",
                    "url": "https://www.sqlite.org/fts5.html",
                    "snippet": "Official SQLite FTS5 documentation.",
                    "query_hint": q,
                }
            ]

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
        return await self._enrich_with_crawled_markdown(deduped)

    def _parse_related_topic(
        self, item: dict[str, object], *, query_hint: str
    ) -> dict[str, str] | None:
        text = str(item.get("Text") or "").strip()
        first_url = str(item.get("FirstURL") or "").strip()
        if not text or not first_url:
            return None
        title = text.split(" - ", 1)[0].strip() or "Web source"
        return {"title": title, "url": first_url, "snippet": text, "query_hint": query_hint}

    async def _enrich_with_crawled_markdown(
        self, sources: list[dict[str, str]]
    ) -> list[dict[str, str]]:
        if not sources or AsyncWebCrawler is None:
            return sources
        enriched: list[dict[str, str]] = []
        async with AsyncWebCrawler() as crawler:
            for source in sources:
                url = source.get("url", "").strip()
                if not url:
                    enriched.append(source)
                    continue
                markdown = await self._crawl_markdown(crawler, url)
                if not markdown:
                    enriched.append(source)
                    continue
                focused_markdown = self._filter_markdown_for_query(
                    markdown=markdown,
                    query=source.get("query_hint", ""),
                )
                snippet = self._extract_snippet(focused_markdown)
                item = dict(source)
                item["snippet"] = snippet or source.get("snippet", "")
                item["markdown"] = focused_markdown[: settings.web_research_max_markdown_chars]
                enriched.append(item)
        return enriched

    async def _crawl_markdown(self, crawler: AsyncWebCrawler, url: str) -> str:
        try:
            result = await crawler.arun(url=url)
        except Exception:
            return ""
        base = result._results[0] if hasattr(result, "_results") and result._results else result
        if not getattr(base, "success", False):
            return ""
        markdown_obj = getattr(base, "markdown", "")
        if isinstance(markdown_obj, str):
            return markdown_obj
        if isinstance(markdown_obj, dict):
            raw = markdown_obj.get("raw_markdown")
            with_citations = markdown_obj.get("markdown_with_citations")
            return str(raw or with_citations or "")
        return str(markdown_obj or "")

    def _extract_snippet(self, markdown: str) -> str:
        for line in markdown.splitlines():
            text = line.strip()
            if not text:
                continue
            if text.startswith("#"):
                continue
            if text.startswith("[ !["):
                continue
            if text.startswith("[") and "](" in text:
                continue
            if len(text) < 40:
                continue
            return text[:400]
        return ""

    def _filter_markdown_for_query(self, *, markdown: str, query: str) -> str:
        if not markdown.strip():
            return markdown
        tokens = self._query_tokens(query)
        blocks = self._markdown_blocks(markdown)
        if not blocks:
            return markdown
        if not tokens:
            return markdown

        scored: list[tuple[int, str]] = []
        for block in blocks:
            lower = block.lower()
            score = sum(1 for token in tokens if token in lower)
            if score > 0:
                scored.append((score, block))
        if not scored:
            return markdown

        scored.sort(key=lambda x: x[0], reverse=True)
        selected: list[str] = []
        current_len = 0
        max_len = settings.web_research_max_markdown_chars
        for _, block in scored:
            block_len = len(block)
            if current_len + block_len > max_len and selected:
                break
            selected.append(block)
            current_len += block_len + 2
            if current_len >= max_len:
                break
        return "\n\n".join(selected) if selected else markdown

    def _query_tokens(self, query: str) -> set[str]:
        tokens = re.findall(r"[A-Za-z0-9_]{2,}|[\u4e00-\u9fff]{2,}", query.lower())
        stop = {
            "what",
            "how",
            "why",
            "when",
            "where",
            "which",
            "use",
            "using",
            "with",
            "and",
            "the",
            "for",
            "can",
            "you",
            "your",
        }
        return {token for token in tokens if token not in stop}

    def _markdown_blocks(self, markdown: str) -> list[str]:
        chunks = re.split(r"\n{2,}", markdown)
        blocks: list[str] = []
        for chunk in chunks:
            text = chunk.strip()
            if len(text) < 30:
                continue
            if text.startswith("[ !["):
                continue
            blocks.append(text)
        return blocks

    async def _search_via_duckduckgo_html(
        self, query: str, limit: int
    ) -> list[dict[str, str]]:
        search_url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"
        try:
            async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
                resp = await client.get(search_url)
                resp.raise_for_status()
                doc = lxml_html.fromstring(resp.text)
        except Exception:
            return []
        links = doc.xpath("//a[contains(@class, 'result__a')]")
        out: list[dict[str, str]] = []
        for anchor in links:
            title = " ".join(anchor.text_content().split()).strip()
            href = (anchor.get("href") or "").strip()
            href = self._normalize_search_href(href)
            if not title or not href:
                continue
            out.append(
                {
                    "title": title,
                    "url": href,
                    "snippet": title,
                    "query_hint": query,
                }
            )
            if len(out) >= limit:
                break
        return out

    def _normalize_search_href(self, href: str) -> str:
        parsed = urlparse(href)
        if "duckduckgo.com" not in parsed.netloc:
            return href
        qs = parse_qs(parsed.query)
        uddg = qs.get("uddg")
        if not uddg:
            return href
        return unquote(uddg[0])
