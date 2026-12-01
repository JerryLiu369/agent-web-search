from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .. import __version__
from ..errors import exception_error, http_error
from ..model_pool import RoundRobinModels, configured_models
from ..models import ProviderResponse, SearchRequest, SearchResult
from ..prompting import search_prompt
from .base import Provider

DEFAULT_MODELS = ["gpt-5-mini"]
DEFAULT_BASE_URL = "https://api.openai.com/v1"
DEFAULT_TOOL_TYPE = "web_search"
DEFAULT_TIMEOUT = 60.0
DEFAULT_REDIRECT_TIMEOUT = 4.0

GROUNDING_REDIRECT_HOST = "vertexaisearch.cloud.google.com"
GROUNDING_REDIRECT_PREFIX = "/grounding-api-redirect/"

BASE_URL_ENV = "AGENT_WEB_SEARCH_RESPONSES_BASE_URL"
# Deprecated alias kept for backward compatibility; prefer BASE_URL_ENV.
ENDPOINT_ENV = "AGENT_WEB_SEARCH_RESPONSES_ENDPOINT"
API_KEY_ENV = "AGENT_WEB_SEARCH_RESPONSES_API_KEY"
MODEL_ENV = "AGENT_WEB_SEARCH_RESPONSES_MODELS"
TOOL_TYPE_ENV = "AGENT_WEB_SEARCH_RESPONSES_TOOL_TYPE"
REASONING_EFFORT_ENV = "AGENT_WEB_SEARCH_RESPONSES_REASONING_EFFORT"
TIMEOUT_ENV = "AGENT_WEB_SEARCH_RESPONSES_TIMEOUT"

USER_AGENT = f"agent-web-search/{__version__}"


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def is_grounding_redirect_url(url: str) -> bool:
    """Return True if URL is a Google Vertex grounding redirect link."""
    if not url:
        return False
    parsed = urllib.parse.urlsplit(url)
    return (
        parsed.scheme in {"http", "https"}
        and parsed.netloc.lower() == GROUNDING_REDIRECT_HOST
        and parsed.path.startswith(GROUNDING_REDIRECT_PREFIX)
    )


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def resolve_redirect_url(
    url: str,
    timeout: float = DEFAULT_REDIRECT_TIMEOUT,
) -> str:
    """Resolve a single redirect URL via Location header, falling back on error."""
    if not is_grounding_redirect_url(url):
        return url
    opener = urllib.request.build_opener(_NoRedirectHandler())
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(
            url,
            headers={"User-Agent": USER_AGENT},
            method=method,
        )
        try:
            with opener.open(req, timeout=timeout) as response:
                location = _text(response.headers.get("Location"))
        except urllib.error.HTTPError as exc:
            location = _text(exc.headers.get("Location")) if exc.headers else ""
            code = exc.code
            exc.close()
            if code in {301, 302, 303, 307, 308} and location:
                resolved = urllib.parse.urljoin(url, location)
                if urllib.parse.urlsplit(resolved).scheme in {"http", "https"}:
                    return resolved
                return url
            if method == "HEAD" and code in {400, 403, 405, 501}:
                continue
            return url
        except Exception:  # noqa: BLE001 - redirect lookup is best-effort
            return url
        if location:
            resolved = urllib.parse.urljoin(url, location)
            if urllib.parse.urlsplit(resolved).scheme in {"http", "https"}:
                return resolved
        if method == "HEAD":
            continue
        return url
    return url


def _resolve_result_urls(
    results: list[SearchResult],
    timeout: float = DEFAULT_REDIRECT_TIMEOUT,
) -> list[SearchResult]:
    """Resolve Vertex grounding redirect URLs concurrently and deduplicate."""
    redirect_urls = list(
        dict.fromkeys(r.url for r in results if is_grounding_redirect_url(r.url))
    )
    if not redirect_urls:
        return results

    resolved_map: dict[str, str] = {}
    workers = min(8, len(redirect_urls))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(resolve_redirect_url, url, timeout): url
            for url in redirect_urls
        }
        for future, orig in futures.items():
            try:
                resolved_map[orig] = future.result()
            except Exception:  # noqa: BLE001 - best-effort fallback
                resolved_map[orig] = orig

    deduped: list[SearchResult] = []
    seen: dict[str, SearchResult] = {}
    for item in results:
        canonical = resolved_map.get(item.url, item.url)
        existing = seen.get(canonical)
        if existing is None:
            item.url = canonical
            seen[canonical] = item
            deduped.append(item)
        elif not existing.title and item.title:
            existing.title = item.title
    return deduped


def _endpoint(base_url: str) -> str:
    base = _text(base_url).rstrip("/")
    if not base:
        return ""
    if base.endswith("/responses"):
        return base
    if base.endswith("/v1"):
        return f"{base}/responses"
    return f"{base}/v1/responses"


def _resolve_base_url(base_url: str | None, endpoint: str | None = None) -> str:
    if base_url is not None:
        return base_url
    if endpoint is not None:
        return endpoint
    env = os.getenv(BASE_URL_ENV, "") or os.getenv(ENDPOINT_ENV, "")
    return env if _text(env) else DEFAULT_BASE_URL


def _resolve_api_key(explicit: str | None) -> str:
    if explicit is not None:
        return explicit
    return os.getenv(API_KEY_ENV, "") or os.getenv("OPENAI_API_KEY", "")


def _resolve_tool_type(explicit: str | None) -> str:
    if explicit is not None:
        return _text(explicit) or DEFAULT_TOOL_TYPE
    return _text(os.getenv(TOOL_TYPE_ENV, "")) or DEFAULT_TOOL_TYPE


def _resolve_reasoning_effort(explicit: str | None) -> str:
    if explicit is not None:
        return _text(explicit)
    return _text(os.getenv(REASONING_EFFORT_ENV, ""))


def _resolve_timeout(explicit: float | None) -> float:
    raw = _text(os.getenv(TIMEOUT_ENV, ""))
    if raw:
        try:
            override = float(raw)
        except (TypeError, ValueError):
            override = math.nan
        if math.isfinite(override) and override > 0:
            return override
    if explicit is not None:
        return explicit
    return DEFAULT_TIMEOUT


def build_payload(
    prompt: str,
    model: str,
    tool_type: str,
    reasoning_effort: str = "",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "input": prompt,
        "tools": [{"type": tool_type}],
    }
    effort = _text(reasoning_effort)
    if effort:
        payload["reasoning"] = {"effort": effort}
    return payload


def parse(
    data: dict[str, Any],
    max_results: int = 5,
    tool_type: str = DEFAULT_TOOL_TYPE,
) -> ProviderResponse:
    """Parse an OpenAI Responses API payload with a web-search tool call."""
    try:
        limit = max(1, int(max_results))
    except (TypeError, ValueError):
        limit = 5

    answer_parts: list[str] = []
    results: list[SearchResult] = []
    seen: dict[str, SearchResult] = {}
    searched = False

    def _add_or_backfill(url: str, title: str) -> None:
        existing = seen.get(url)
        if existing is None:
            item = SearchResult(title=title, url=url, provider="responses")
            seen[url] = item
            results.append(item)
        elif not existing.title and title:
            existing.title = title

    output = data.get("output") if isinstance(data, dict) else []
    if not isinstance(output, list):
        output = []

    for item in output:
        if not isinstance(item, dict):
            continue
        item_type = item.get("type", "")
        if not isinstance(item_type, str):
            continue
        if "web_search_call" in item_type or (tool_type and tool_type in item_type):
            searched = True
            action = item.get("action")
            sources = action.get("sources") if isinstance(action, dict) else []
            if not isinstance(sources, list):
                continue
            for source in sources:
                if not isinstance(source, dict):
                    continue
                url = _text(source.get("url"))
                if not url:
                    continue
                _add_or_backfill(url, _text(source.get("title")))

    for item in output:
        if not isinstance(item, dict) or item.get("type") != "message":
            continue
        contents = item.get("content") or []
        if isinstance(contents, dict):
            contents = [contents]
        if not isinstance(contents, list):
            continue
        for content in contents:
            if not isinstance(content, dict):
                continue
            if content.get("type") in {"output_text", "text"}:
                text = _text(content.get("text"))
                if text:
                    answer_parts.append(text)
            annotations = content.get("annotations") or []
            if not isinstance(annotations, list):
                continue
            for annotation in annotations:
                if not isinstance(annotation, dict):
                    continue
                if annotation.get("type") != "url_citation":
                    continue
                url = _text(annotation.get("url"))
                if not url:
                    continue
                _add_or_backfill(url, _text(annotation.get("title")))

    answer = "\n\n".join(answer_parts)
    if not answer and isinstance(data.get("output_text"), str):
        answer = _text(data.get("output_text"))
    if results:
        searched = True

    return ProviderResponse(
        provider="responses",
        answer=answer,
        results=results[:limit],
        model=_text(data.get("model")),
        searched=searched,
    )


class ResponsesProvider(Provider):
    """Generic OpenAI Responses API client with a web-search tool."""

    name = "responses"
    parse = staticmethod(parse)

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        endpoint: str | None = None,
        models: list[str] | None = None,
        tool_type: str | None = None,
        timeout: float | None = None,
        reasoning_effort: str | None = None,
    ):
        self.api_key = _resolve_api_key(api_key)
        configured_base_url = _resolve_base_url(base_url, endpoint)
        self.endpoint = _endpoint(configured_base_url)
        self.models = configured_models(
            models=models,
            env_name=MODEL_ENV,
            defaults=DEFAULT_MODELS,
        )
        self.tool_type = _resolve_tool_type(tool_type)
        self.reasoning_effort = _resolve_reasoning_effort(reasoning_effort)
        self.timeout = _resolve_timeout(timeout)
        self._model_pool = RoundRobinModels(self.models)

    def search(self, request: SearchRequest) -> ProviderResponse:
        model = self._model_pool.next()
        if not self.api_key:
            return ProviderResponse(
                provider=self.name,
                model=model,
                error=f"{API_KEY_ENV} is not set",
            )
        if not self.endpoint:
            return ProviderResponse(
                provider=self.name,
                model=model,
                error=f"{BASE_URL_ENV} is not set",
            )
        prompt = search_prompt(
            request.query,
            time_range=request.time_range,
            max_results=request.max_results,
        )
        payload = build_payload(
            prompt,
            model,
            self.tool_type,
            self.reasoning_effort,
        )
        req = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode(),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                data = json.loads(response.read().decode(errors="replace"))
            if not isinstance(data, dict):
                return ProviderResponse(
                    provider=self.name,
                    model=model,
                    error="responses response JSON must be an object",
                )
            parsed = self.parse(
                data,
                max_results=request.max_results,
                tool_type=self.tool_type,
            )
            parsed.model = _text(data.get("model")) or model
            if parsed.results:
                parsed.results = _resolve_result_urls(
                    parsed.results,
                    timeout=min(DEFAULT_REDIRECT_TIMEOUT, self.timeout),
                )
            return parsed
        except urllib.error.HTTPError as exc:
            return ProviderResponse(
                provider=self.name,
                model=model,
                error=http_error(self.name, exc.code),
            )
        except Exception as exc:  # noqa: BLE001 - provider/network errors vary
            return ProviderResponse(
                provider=self.name,
                model=model,
                error=exception_error(self.name, exc),
            )
