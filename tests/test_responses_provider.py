from __future__ import annotations

import json
import urllib.error
from unittest.mock import patch

import pytest

from agent_web_search.models import SearchRequest
from agent_web_search.providers.responses import (
    ResponsesProvider,
    build_payload,
    is_grounding_redirect_url,
    parse,
    resolve_redirect_url,
)
from agent_web_search.registry import PROVIDER_SPECS


class _Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        if isinstance(self.data, bytes):
            return self.data
        return json.dumps(self.data).encode()


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError(
        "https://gateway.test/v1/responses",
        code,
        "error",
        hdrs={},  # type: ignore[arg-type]
        fp=None,
    )


def _standard_body() -> dict:
    return {
        "id": "resp_123",
        "object": "response",
        "status": "completed",
        "model": "gpt-5-mini",
        "output": [
            {"id": "rs_01", "type": "reasoning", "summary": "..."},
            {
                "id": "ws_01",
                "type": "web_search_call",
                "status": "completed",
                "action": {
                    "type": "search",
                    "query": "2026 US Open winner",
                    "sources": [
                        {
                            "type": "url",
                            "url": "https://www.usopen.org/news/a",
                            "title": "US Open Official",
                        },
                        {
                            "type": "url",
                            "url": "https://www.usopen.org/news/a",
                            "title": "duplicate",
                        },
                        {"type": "url", "url": "", "title": "empty"},
                    ],
                },
            },
            {
                "id": "msg_01",
                "type": "message",
                "role": "assistant",
                "content": [
                    {
                        "type": "output_text",
                        "text": "Alexander Zverev won the 2026 US Open.",
                        "annotations": [
                            {
                                "type": "url_citation",
                                "url": "https://www.usopen.org/news/b",
                                "title": "usopen.org",
                                "start_index": 0,
                                "end_index": 20,
                            }
                        ],
                    }
                ],
            },
        ],
    }


def test_provider_is_registered_with_its_credential_env():
    spec = PROVIDER_SPECS["responses"]

    assert spec.provider_type is ResponsesProvider
    assert spec.credential_env == "AGENT_WEB_SEARCH_RESPONSES_API_KEY"


def test_build_payload_uses_configured_tool_type():
    payload = build_payload("search prompt", "model-a", "web_search")

    assert payload == {
        "model": "model-a",
        "input": "search prompt",
        "tools": [{"type": "web_search"}],
    }


def test_build_payload_reasoning_effort_handling():
    assert "reasoning" not in build_payload("search prompt", "model-a", "web_search")
    assert "reasoning" not in build_payload(
        "search prompt", "model-a", "web_search", "   "
    )
    assert build_payload("search prompt", "model-a", "web_search", "  medium  ") == {
        "model": "model-a",
        "input": "search prompt",
        "tools": [{"type": "web_search"}],
        "reasoning": {"effort": "medium"},
    }


def test_parse_standard_response_with_reasoning_first():
    response = parse(_standard_body(), max_results=10)

    assert response.provider == "responses"
    assert response.model == "gpt-5-mini"
    assert response.searched is True
    assert response.answer == "Alexander Zverev won the 2026 US Open."
    assert [(row.title, row.url) for row in response.results] == [
        ("US Open Official", "https://www.usopen.org/news/a"),
        ("usopen.org", "https://www.usopen.org/news/b"),
    ]


def test_parse_applies_max_results_limit():
    response = parse(_standard_body(), max_results=1)

    assert len(response.results) == 1
    assert response.results[0].url == "https://www.usopen.org/news/a"


def test_parse_annotations_only_without_sources():
    response = parse(
        {
            "model": "model-a",
            "output": [
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": "answer with citation",
                            "annotations": [
                                {
                                    "type": "url_citation",
                                    "url": "https://example.test/cited",
                                    "title": "Cited",
                                }
                            ],
                        }
                    ],
                }
            ],
        }
    )

    assert response.searched is True
    assert response.answer == "answer with citation"
    assert [(row.title, row.url) for row in response.results] == [
        ("Cited", "https://example.test/cited")
    ]


def test_parse_message_without_urls_marks_not_searched():
    response = parse(
        {
            "model": "model-a",
            "output": [
                {
                    "type": "message",
                    "content": [{"type": "output_text", "text": "direct answer"}],
                }
            ],
        }
    )

    assert response.answer == "direct answer"
    assert response.results == []
    assert response.searched is False


def test_parse_matches_custom_tool_type():
    response = parse(
        {
            "output": [
                {
                    "type": "custom_search_call",
                    "action": {
                        "sources": [{"url": "https://custom.test", "title": "Custom"}]
                    },
                }
            ]
        },
        tool_type="custom_search",
    )

    assert response.searched is True
    assert response.results[0].url == "https://custom.test"


def test_parse_backfills_source_title_from_annotation():
    response = parse(
        {
            "output": [
                {
                    "type": "web_search_call",
                    "status": "completed",
                    "action": {
                        "sources": [{"url": "https://example.test/page"}],
                    },
                },
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": "answer",
                            "annotations": [
                                {
                                    "type": "url_citation",
                                    "url": "https://example.test/page",
                                    "title": "Example Page",
                                }
                            ],
                        }
                    ],
                },
            ],
        }
    )

    assert response.searched is True
    assert len(response.results) == 1
    assert response.results[0].url == "https://example.test/page"
    assert response.results[0].title == "Example Page"


def test_parse_handles_malformed_output():
    assert parse({"output": None}).results == []
    assert parse({"output": "bad"}).results == []
    assert parse({"output": [{"type": "message", "content": "bad"}]}).results == []
    assert parse({}).searched is False


def test_provider_reads_env_base_url_models_and_tool_type(monkeypatch):
    monkeypatch.setenv(
        "AGENT_WEB_SEARCH_RESPONSES_BASE_URL", "https://gateway.test/v1/"
    )
    monkeypatch.delenv("AGENT_WEB_SEARCH_RESPONSES_ENDPOINT", raising=False)
    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_API_KEY", "env-key")
    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_MODELS", "model-a,model-b\nmodel-a")
    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_TOOL_TYPE", "custom_search")

    provider = ResponsesProvider()

    assert provider.endpoint == "https://gateway.test/v1/responses"
    assert provider.models == ["model-a", "model-b"]
    assert provider.tool_type == "custom_search"


def test_provider_base_url_appends_v1_responses_when_needed():
    assert (
        ResponsesProvider(api_key="k", base_url="https://api.openai.com").endpoint
        == "https://api.openai.com/v1/responses"
    )
    assert (
        ResponsesProvider(api_key="k", base_url="https://api.openai.com/v1").endpoint
        == "https://api.openai.com/v1/responses"
    )
    assert (
        ResponsesProvider(
            api_key="k", base_url="https://api.openai.com/v1/responses"
        ).endpoint
        == "https://api.openai.com/v1/responses"
    )


def test_provider_defaults_to_openai_base_url_and_model(monkeypatch):
    monkeypatch.delenv("AGENT_WEB_SEARCH_RESPONSES_BASE_URL", raising=False)
    monkeypatch.delenv("AGENT_WEB_SEARCH_RESPONSES_ENDPOINT", raising=False)
    monkeypatch.delenv("AGENT_WEB_SEARCH_RESPONSES_MODELS", raising=False)

    provider = ResponsesProvider(api_key="k")

    assert provider.endpoint == "https://api.openai.com/v1/responses"
    assert provider.models == ["gpt-5-mini"]


def test_provider_supports_legacy_endpoint_env(monkeypatch):
    monkeypatch.delenv("AGENT_WEB_SEARCH_RESPONSES_BASE_URL", raising=False)
    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_ENDPOINT", "https://legacy.test/v1/")

    assert ResponsesProvider(api_key="k").endpoint == "https://legacy.test/v1/responses"


def test_provider_falls_back_to_openai_key(monkeypatch):
    monkeypatch.delenv("AGENT_WEB_SEARCH_RESPONSES_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    assert ResponsesProvider(models=["m"]).api_key == "openai-key"

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    assert ResponsesProvider(models=["m"]).api_key == ""


def test_explicit_empty_api_key_does_not_fall_back_to_environment(monkeypatch):
    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_API_KEY", "env-key")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-key")

    assert ResponsesProvider(api_key="", models=["m"]).api_key == ""


def test_provider_requires_base_url_and_credentials():
    missing_key = ResponsesProvider(
        api_key="", base_url="https://gateway.test/v1", models=["m"]
    )
    assert (
        missing_key.search(SearchRequest("q")).error
        == "AGENT_WEB_SEARCH_RESPONSES_API_KEY is not set"
    )

    missing_base_url = ResponsesProvider(api_key="key", base_url="", models=["m"])
    assert (
        missing_base_url.search(SearchRequest("q")).error
        == "AGENT_WEB_SEARCH_RESPONSES_BASE_URL is not set"
    )


def test_provider_posts_responses_payload_and_parses_response():
    provider = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["model-a"],
    )

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(_standard_body()),
    ) as opened:
        response = provider.search(SearchRequest("question", max_results=5))

    request = opened.call_args.args[0]
    payload = json.loads(request.data)
    assert request.full_url == "https://gateway.test/v1/responses"
    assert request.headers["Authorization"] == "Bearer test-key"
    assert payload["model"] == "model-a"
    assert payload["tools"] == [{"type": "web_search"}]
    assert "reasoning" not in payload
    assert payload["input"].startswith("Search")
    assert response.answer == "Alexander Zverev won the 2026 US Open."
    assert response.results[0].url == "https://www.usopen.org/news/a"
    assert response.model == "gpt-5-mini"


def test_provider_reasoning_effort_env_and_explicit_overrides(monkeypatch):
    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_REASONING_EFFORT", "  medium  ")
    from_env = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["model-a"],
    )
    assert from_env.reasoning_effort == "medium"

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(_standard_body()),
    ) as opened:
        from_env.search(SearchRequest("question"))
    env_payload = json.loads(opened.call_args.args[0].data)
    assert env_payload["reasoning"] == {"effort": "medium"}

    explicit_override = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["model-a"],
        reasoning_effort=" high ",
    )
    assert explicit_override.reasoning_effort == "high"

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(_standard_body()),
    ) as opened:
        explicit_override.search(SearchRequest("question"))
    override_payload = json.loads(opened.call_args.args[0].data)
    assert override_payload["reasoning"] == {"effort": "high"}

    explicit_blank = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["model-a"],
        reasoning_effort="   ",
    )
    assert explicit_blank.reasoning_effort == ""

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(_standard_body()),
    ) as opened:
        explicit_blank.search(SearchRequest("question"))
    blank_payload = json.loads(opened.call_args.args[0].data)
    assert "reasoning" not in blank_payload

    monkeypatch.setenv("AGENT_WEB_SEARCH_RESPONSES_REASONING_EFFORT", " \t ")
    blank_env = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["model-a"],
    )
    assert blank_env.reasoning_effort == ""

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(_standard_body()),
    ) as opened:
        blank_env.search(SearchRequest("question"))
    blank_env_payload = json.loads(opened.call_args.args[0].data)
    assert "reasoning" not in blank_env_payload


def test_provider_rotates_models_round_robin():
    provider = ResponsesProvider(
        api_key="key",
        base_url="https://gateway.test/v1",
        models=["model-a", "model-b"],
    )
    seen = []
    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        side_effect=[
            _Response({"output": [], "model": "model-a"}),
            _Response({"output": [], "model": "model-b"}),
        ],
    ) as opened:
        provider.search(SearchRequest("q"))
        seen.append(json.loads(opened.call_args.args[0].data)["model"])
        provider.search(SearchRequest("q"))
        seen.append(json.loads(opened.call_args.args[0].data)["model"])

    assert seen == ["model-a", "model-b"]


@pytest.mark.parametrize("status", [401, 429, 500, 502])
def test_provider_maps_http_errors_without_leaking_key(status):
    provider = ResponsesProvider(
        api_key="test-secret",
        base_url="https://gateway.test/v1",
        models=["m"],
    )

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        side_effect=_http_error(status),
    ):
        response = provider.search(SearchRequest("question"))

    assert response.error == f"responses HTTP {status}"
    assert "test-secret" not in response.error


def test_provider_reports_invalid_json_and_non_object_response():
    provider = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["m"],
    )

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(b"not-json"),
    ):
        invalid = provider.search(SearchRequest("question"))

    with patch(
        "agent_web_search.providers.responses.urllib.request.urlopen",
        return_value=_Response(["not", "an", "object"]),
    ):
        non_object = provider.search(SearchRequest("question"))

    assert "test-key" not in (invalid.error or "")
    assert "test-key" not in (non_object.error or "")
    assert non_object.error == "responses response JSON must be an object"


def test_is_grounding_redirect_url():
    assert is_grounding_redirect_url(
        "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ123"
    )
    assert not is_grounding_redirect_url("https://example.com/page")
    assert not is_grounding_redirect_url(
        "https://vertexaisearch.cloud.google.com/other/path"
    )


def test_resolve_redirect_url_uses_head_then_get_and_falls_back():
    redirect_url = (
        "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ123"
    )

    class _FakeOpener:
        def __init__(self, handler):
            self.handler = handler

        def open(self, req, timeout=None):
            return self.handler(req, timeout)

    def head_302(req, _timeout):
        raise urllib.error.HTTPError(
            req.full_url,
            302,
            "Found",
            {"Location": "https://canonical.example/article"},  # type: ignore[arg-type]
            None,
        )

    with patch(
        "agent_web_search.providers.responses.urllib.request.build_opener",
        return_value=_FakeOpener(head_302),
    ):
        assert resolve_redirect_url(redirect_url) == "https://canonical.example/article"

    methods = []

    def head_405_then_get_302(req, _timeout):
        methods.append(req.get_method())
        if req.get_method() == "HEAD":
            raise urllib.error.HTTPError(
                req.full_url,
                405,
                "Method Not Allowed",
                {},
                None,  # type: ignore[arg-type]
            )
        raise urllib.error.HTTPError(
            req.full_url,
            302,
            "Found",
            {"Location": "https://canonical.example/from-get"},  # type: ignore[arg-type]
            None,
        )

    with patch(
        "agent_web_search.providers.responses.urllib.request.build_opener",
        return_value=_FakeOpener(head_405_then_get_302),
    ):
        assert (
            resolve_redirect_url(redirect_url) == "https://canonical.example/from-get"
        )
    assert methods == ["HEAD", "GET"]

    def timeout_err(_req, _timeout):
        raise TimeoutError("timed out")

    with patch(
        "agent_web_search.providers.responses.urllib.request.build_opener",
        return_value=_FakeOpener(timeout_err),
    ):
        assert resolve_redirect_url(redirect_url) == redirect_url


def test_provider_resolves_and_deduplicates_grounding_redirect_urls():
    r1 = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ1"
    r2 = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ2"
    r3 = "https://vertexaisearch.cloud.google.com/grounding-api-redirect/AUZIYQ3"
    body = {
        "model": "gemini-3.8-flash",
        "output": [
            {
                "type": "web_search_call",
                "action": {
                    "sources": [
                        {"url": r1, "title": ""},
                        {"url": r2, "title": "Canonical Title"},
                        {"url": r3, "title": "Fallback Title"},
                    ]
                },
            }
        ],
    }
    provider = ResponsesProvider(
        api_key="test-key",
        base_url="https://gateway.test/v1",
        models=["gemini-3.8-flash"],
    )

    def fake_resolve(url, timeout=4.0):
        return {
            r1: "https://example.org/post",
            r2: "https://example.org/post",
            r3: r3,
        }.get(url, url)

    with (
        patch(
            "agent_web_search.providers.responses.urllib.request.urlopen",
            return_value=_Response(body),
        ),
        patch(
            "agent_web_search.providers.responses.resolve_redirect_url",
            side_effect=fake_resolve,
        ),
    ):
        resp = provider.search(SearchRequest("question", max_results=5))

    assert [(row.url, row.title) for row in resp.results] == [
        ("https://example.org/post", "Canonical Title"),
        (r3, "Fallback Title"),
    ]
