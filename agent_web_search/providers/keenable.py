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

ENDPOINT = "https://api.keenable.ai"
APP_TITLE = "agent-web-search"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
TIME_RANGE_MAP = {"d": "1d", "w": "7d", "m": "30d", "y": "365d"}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class KeenableProvider(Provider):
    """Keenable Search API: free keyless endpoint, or keyed with KEENABLE_API_KEY."""

    name = "keenable"

    def __init__(self, api_key: str | None = None, timeout: float = 60):
        self.api_key = (
            api_key if api_key is not None else os.getenv("KEENABLE_API_KEY", "")
        )
        self.endpoint = os.getenv(
            "AGENT_WEB_SEARCH_KEENABLE_ENDPOINT", ENDPOINT
        ).rstrip("/")
        self.timeout = timeout

    def _parse(self, data: object, limit: int) -> ProviderResponse:
        if not isinstance(data, dict) or not isinstance(data.get("results"), list):
            raise ValueError("invalid Keenable response")
        results = []
        for item in data["results"][:limit]:
            if not isinstance(item, dict):
                raise ValueError("invalid Keenable result")
            url = item.get("url")
            title = item.get("title") or ""
            snippet = item.get("snippet") or ""
            published_at = item.get("published_at")
            if not isinstance(published_at, str):
                published_at = None
            if (
                not isinstance(url, str)
                or urlsplit(url).scheme not in {"http", "https"}
                or not urlsplit(url).netloc
                or not isinstance(title, str)
                or not isinstance(snippet, str)
            ):
                raise ValueError("invalid Keenable result fields")
            results.append(
                SearchResult(
                    title=title.strip(),
                    url=url,
                    description=clean_snippet(snippet),
                    provider=self.name,
                    published_at=published_at,
                )
            )
        return ProviderResponse(provider=self.name, results=results, searched=True)

    def search(self, request: SearchRequest) -> ProviderResponse:
        payload = {
            "query": request.query,
            "max_results": max(1, min(50, request.max_results)),
            # Card URLs expire after a day; keep real result URLs.
            "disable_cards": True,
        }
        if request.time_range in TIME_RANGE_MAP:
            payload["published_after"] = TIME_RANGE_MAP[request.time_range]
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key:
            headers["X-API-Key"] = self.api_key
            path = "/v1/search"
        else:
            headers["X-Keenable-Title"] = APP_TITLE
            path = "/v1/search/public"
        try:
            req = urllib.request.Request(
                self.endpoint + path,
                data=json.dumps(payload).encode(),
                headers=headers,
                method="POST",
            )
            opener = urllib.request.build_opener(_NoRedirect())
            with opener.open(req, timeout=self.timeout) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ValueError("Keenable response exceeds size limit")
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
