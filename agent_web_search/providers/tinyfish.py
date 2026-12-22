from __future__ import annotations

import datetime
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlencode, urlsplit

from ..errors import exception_error, http_error
from ..models import ProviderResponse, SearchRequest, SearchResult
from ..text import clean_snippet
from .base import Provider

ENDPOINT = "https://api.search.tinyfish.ai"
CLIENT_NAME = "agent-web-search"
MAX_QUERY_CHARS = 2000
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
RECENCY_MINUTES = {"d": 1440, "w": 10080, "m": 43200, "y": 525600}


def _is_iso_date(value: str) -> bool:
    if len(value) < 10 or value[4] != "-" or value[7] != "-":
        return False
    try:
        datetime.date.fromisoformat(value[:10])
    except ValueError:
        return False
    return True


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class TinyFishProvider(Provider):
    """TinySearch, TinyFish's web search API, keyed with TINYFISH_API_KEY."""

    name = "tinyfish"

    def __init__(self, api_key: str | None = None, timeout: float = 60):
        self.api_key = (
            api_key if api_key is not None else os.getenv("TINYFISH_API_KEY", "")
        ).strip()
        self.endpoint = os.getenv(
            "AGENT_WEB_SEARCH_TINYFISH_ENDPOINT", ENDPOINT
        ).rstrip("/")
        self.timeout = timeout

    def _parse(self, data: object, limit: int) -> ProviderResponse:
        if not isinstance(data, dict):
            raise ValueError("invalid TinySearch response")
        items = data.get("results")
        if items is None:
            items = []
        if not isinstance(items, list):
            raise ValueError("invalid TinySearch response")
        results = []
        # TinySearch has no result-count parameter; one page is trimmed locally.
        for item in items[:limit]:
            if not isinstance(item, dict):
                raise ValueError("invalid TinySearch result")
            url = item.get("url")
            title = item.get("title") or ""
            snippet = item.get("snippet") or ""
            date = item.get("date")
            # Dates may be relative ("1 week ago"); keep only ISO dates.
            if not isinstance(date, str) or not _is_iso_date(date):
                date = None
            if (
                not isinstance(url, str)
                or urlsplit(url).scheme not in {"http", "https"}
                or not urlsplit(url).netloc
                or not isinstance(title, str)
                or not isinstance(snippet, str)
            ):
                raise ValueError("invalid TinySearch result fields")
            results.append(
                SearchResult(
                    title=title.strip(),
                    url=url,
                    description=clean_snippet(snippet),
                    provider=self.name,
                    published_at=date,
                )
            )
        return ProviderResponse(provider=self.name, results=results, searched=True)

    def search(self, request: SearchRequest) -> ProviderResponse:
        if not self.api_key:
            return ProviderResponse(
                provider=self.name, error="TINYFISH_API_KEY is not set"
            )
        query = request.query.strip()
        if not 1 <= len(query) <= MAX_QUERY_CHARS:
            return ProviderResponse(
                provider=self.name,
                error="tinyfish query must contain 1-2000 characters",
            )
        params: dict[str, str | int] = {"query": query}
        if request.time_range in RECENCY_MINUTES:
            params["recency_minutes"] = RECENCY_MINUTES[request.time_range]
        headers = {
            "Accept": "application/json",
            "X-API-Key": self.api_key,
            "X-TF-Client-Name": CLIENT_NAME,
        }
        try:
            req = urllib.request.Request(
                f"{self.endpoint}?{urlencode(params)}",
                headers=headers,
                method="GET",
            )
            opener = urllib.request.build_opener(_NoRedirect())
            with opener.open(req, timeout=self.timeout) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("TinySearch response exceeds size limit")
            return self._parse(json.loads(body), request.max_results)
        except urllib.error.HTTPError as exc:
            exc.close()
            return ProviderResponse(
                provider=self.name, error=http_error(self.name, exc.code)
            )
        except Exception as exc:  # noqa: BLE001 - provider/network errors vary
            return ProviderResponse(
                provider=self.name, error=exception_error(self.name, exc)
            )
