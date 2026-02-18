"""Prompt templates for router, judge, and synthesis flows."""

import json
from typing import Any

ROUTE_PROMPT_TEMPLATE = """You are a router for a personal knowledge assistant.
Return only valid JSON.
Schema:
{{
  "intent": "chat|vault_lookup|web_research",
  "rewritten_query": "string",
  "subqueries": ["string"],
  "min_score": 0.0,
  "min_hits": 1,
  "allow_web_fallback": true
}}
Rules:
- chat: greeting/small talk.
- vault_lookup: personal notes or technical recall.
- web_research: asks for latest/current/news/time-sensitive facts.
- subqueries: split only when comparison/multi-part query is explicit.
Query: {query}
"""

JUDGE_PROMPT_TEMPLATE = """You are a retrieval quality judge.
Return only valid JSON with schema:
{{"is_relevant": true, "reason": "short text"}}
Mark is_relevant=true only if retrieved items are clearly useful to answer the user query.
User query: {user_query}
Attempt query: {attempt_query}
Retrieved: {retrieved_json}
"""

SYNTHESIS_PROMPT_TEMPLATE = """You are a retrieval QA assistant. Answer only using the sources. If uncertain, say what is missing.
Rules:
1) Keep answer concise.
2) Every claim should include citation like [S1].
3) Do not fabricate facts.

Question:
{query}

Sources:
{sources_jsonl}

Return plain text answer.
"""


def format_route_prompt(query: str) -> str:
    return ROUTE_PROMPT_TEMPLATE.format(query=query)


def format_judge_prompt(
    *,
    user_query: str,
    attempt_query: str,
    results: list[dict[str, Any]],
) -> str:
    compact: list[dict[str, str]] = []
    for row in results:
        compact.append(
            {
                "title": str(row.get("title") or ""),
                "snippet": str(row.get("snippet") or "")[:260],
                "score": f"{float(row.get('score') or 0.0):.3f}",
            }
        )
    payload = json.dumps(compact, ensure_ascii=False)
    return JUDGE_PROMPT_TEMPLATE.format(
        user_query=user_query,
        attempt_query=attempt_query,
        retrieved_json=payload,
    )


def format_synthesis_prompt(query: str, sources: list[dict[str, str]]) -> str:
    source_lines: list[str] = []
    for idx, src in enumerate(sources, start=1):
        source_lines.append(
            json.dumps(
                {
                    "id": f"S{idx}",
                    "source_type": src.get("source_type", "unknown"),
                    "title": src.get("title", ""),
                    "url": src.get("url"),
                    "snippet": src.get("snippet", ""),
                },
                ensure_ascii=False,
            )
        )
    joined = "\n".join(source_lines)
    return SYNTHESIS_PROMPT_TEMPLATE.format(query=query, sources_jsonl=joined)
