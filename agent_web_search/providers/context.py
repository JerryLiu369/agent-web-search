from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from ..errors import exception_error, http_error
from ..models import ProviderResponse, SearchRequest, SearchResult
from ..text import clean_snippet
from .base import Provider

ENDPOINT = "https://api.context.dev/v1/web/search"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
TIME_RANGE_MAP = {
    "d": "last_24_hours",
    "w": "last_week",
    "m": "last_month",
    "y": "last_year",
}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ContextProvider(Provider):
    """Context search: keyed Highlights or basic personal keyless searches."""

    name = "context"

    def __init__(self, api_key: str | None = None, timeout: float = 60):
        self.api_key = (
            api_key if api_key is not None else os.getenv("CONTEXT_DEV_API_KEY", "")
        )
        self.endpoint = os.getenv("AGENT_WEB_SEARCH_CONTEXT_ENDPOINT", ENDPOINT)
        self.timeout = timeout

    def _parse(self, data: object, limit: int) -> ProviderResponse:
        if (
            not isinstance(data, dict)
            or data.get("partial", False) is not False
            or not isinstance(data.get("results"), list)
        ):
            raise ValueError("invalid Context response")
        results = []
        for item in data["results"][:limit]:
            if not isinstance(item, dict):
                raise ValueError("invalid Context result")
            url = item.get("url")
            title = item.get("title", "")
            description = item.get("description", "")
            if (
                not isinstance(url, str)
                or urlsplit(url).scheme not in {"http", "https"}
                or not urlsplit(url).netloc
                or not isinstance(title, str)
                or not isinstance(description, str)
            ):
                raise ValueError("invalid Context result fields")
            highlights = item.get("highlights")
            excerpts = []
            if (
                self.api_key
                and isinstance(highlights, dict)
                and highlights.get("code") == "SUCCESS"
                and isinstance(highlights.get("highlights"), list)
            ):
                excerpts = [
                    text.strip()
                    for text in highlights["highlights"]
                    if isinstance(text, str) and text.strip()
                ]
            snippet = " ".join(excerpts)
            if not snippet and description.strip():
                snippet = "Description: " + description.strip()
            results.append(
                SearchResult(
                    title=title.strip(),
                    url=url,
                    description=clean_snippet(snippet),
                    provider=self.name,
                )
            )
        return ProviderResponse(provider=self.name, results=results, searched=True)

    def search(self, request: SearchRequest) -> ProviderResponse:
        query = request.query.strip()
        if not 1 <= len(query) <= 500:
            return ProviderResponse(
                provider=self.name, error="context query must contain 1-500 characters"
            )
        payload = {"query": query, "numResults": request.max_results}
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
            payload["highlightsOptions"] = {"enabled": True}
        if request.time_range in TIME_RANGE_MAP:
            payload["freshness"] = TIME_RANGE_MAP[request.time_range]
        try:
            req = urllib.request.Request(
                self.endpoint,
                data=json.dumps(payload).encode(),
                headers=headers,
                method="POST",
            )
            opener = urllib.request.build_opener(_NoRedirect())
            with opener.open(req, timeout=self.timeout) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("Context response exceeds size limit")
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
