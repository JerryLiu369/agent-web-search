from __future__ import annotations

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import parse_qs, urlsplit

import pytest


@pytest.fixture
def tinyfish_cli():
    calls = []
    reply = {"status": 200, "body": {"results": []}}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            parts = urlsplit(self.path)
            calls.append(
                {
                    "path": parts.path,
                    "params": parse_qs(parts.query),
                    "api_key": self.headers.get("X-API-Key"),
                    "client": self.headers.get("X-TF-Client-Name"),
                    "authorization": self.headers.get("Authorization"),
                }
            )
            self.send_response(reply["status"])
            self.send_header("Content-Type", "application/json")
            if reply["status"] == 302:
                self.send_header("Location", "/redirected")
            self.end_headers()
            body = reply["body"]
            self.wfile.write(
                body if isinstance(body, bytes) else json.dumps(body).encode()
            )

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()

    def run(*args, key="synthetic-secret"):
        env = {
            **os.environ,
            "AGENT_WEB_SEARCH_PROVIDERS": "tinyfish",
            "TINYFISH_API_KEY": key,
            "AGENT_WEB_SEARCH_TINYFISH_ENDPOINT": (
                f"http://127.0.0.1:{server.server_port}/"
            ),
            "NO_PROXY": "127.0.0.1",
        }
        return subprocess.run(
            [
                sys.executable,
                "-c",
                "from agent_web_search.cli import main; raise SystemExit(main())",
                *args,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )

    yield run, reply, calls
    server.shutdown()
    server.server_close()
    thread.join()


RESULTS = {
    "query": "q",
    "page": 0,
    "results": [
        {
            "position": 1,
            "site_name": "example.com",
            "title": "Example",
            "url": "https://example.com",
            "snippet": "A short snippet",
            "date": "2026-12-01T00:00:00Z",
        },
        {
            "position": 2,
            "site_name": "example.org",
            "title": None,
            "url": "https://example.org/x",
            "snippet": None,
            "date": "1 week ago",
        },
        {
            "position": 3,
            "title": "Third",
            "url": "https://example.net",
            "date": "2026-99-99junk",
        },
    ],
}


def test_tinyfish_cli_sends_get_with_key_and_trims_results(tinyfish_cli):
    run, reply, calls = tinyfish_cli
    reply["body"] = RESULTS
    result = run("How does TinySearch work?", "--max-results", "3")
    assert result.returncode == 0, result.stderr
    assert calls == [
        {
            "path": "/",
            "params": {"query": ["How does TinySearch work?"]},
            "api_key": "synthetic-secret",
            "client": "agent-web-search",
            "authorization": None,
        }
    ]
    assert json.loads(result.stdout)["providers"]["tinyfish"]["results"] == [
        {
            "title": "Example",
            "url": "https://example.com",
            "description": "A short snippet",
            "published_at": "2026-12-01T00:00:00Z",
        },
        {"url": "https://example.org/x"},
        {"title": "Third", "url": "https://example.net"},
    ]


def test_tinyfish_cli_cuts_page_to_max_results(tinyfish_cli):
    run, reply, _calls = tinyfish_cli
    reply["body"] = RESULTS
    result = run("Research", "--max-results", "1")
    assert result.returncode == 0, result.stderr
    rows = json.loads(result.stdout)["providers"]["tinyfish"]["results"]
    assert [row["url"] for row in rows] == ["https://example.com"]


@pytest.mark.parametrize(
    ("time_range", "expected"),
    [("d", "1440"), ("w", "10080"), ("m", "43200"), ("y", "525600")],
)
def test_tinyfish_cli_maps_time_ranges(tinyfish_cli, time_range, expected):
    run, _reply, calls = tinyfish_cli
    result = run("Research", "--time-range", time_range)
    assert result.returncode == 0, result.stderr
    assert calls[0]["params"]["recency_minutes"] == [expected]


def test_tinyfish_cli_null_results_are_empty(tinyfish_cli):
    run, reply, _calls = tinyfish_cli
    reply["body"] = {"query": "q", "page": 0, "results": None}
    result = run("Research")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["providers"]["tinyfish"] == {"results": []}


@pytest.mark.parametrize(
    ("key", "query"),
    [("", "Research"), ("   ", "Research"), ("synthetic-secret", "q" * 2001)],
)
def test_tinyfish_cli_refuses_without_calling(tinyfish_cli, key, query):
    run, _reply, calls = tinyfish_cli
    result = run(query, key=key)
    assert result.returncode == 1
    assert json.loads(result.stderr)["error"]["code"] == "all_providers_failed"
    assert calls == []


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"results": {}},
        {"results": ["x"]},
        {"results": [{"url": 23}]},
        {"results": [{"url": "javascript:alert(1)"}]},
        {"results": [{"url": "https://example.com", "snippet": 5}]},
        b"not json",
        b"x" * (2 * 1024 * 1024 + 1),
    ],
)
def test_tinyfish_cli_rejects_invalid_output(tinyfish_cli, body):
    run, reply, calls = tinyfish_cli
    reply["body"] = body
    result = run("Research")
    assert result.returncode == 1
    assert result.stdout == ""
    assert json.loads(result.stderr)["error"]["code"] == "all_providers_failed"
    assert len(calls) == 1


@pytest.mark.parametrize("status", [302, 401, 402, 403, 429, 500])
def test_tinyfish_cli_http_failure_never_retries_or_leaks(tinyfish_cli, status):
    run, reply, calls = tinyfish_cli
    reply.update(status=status, body={"message": "synthetic-secret repr\\'detail"})
    result = run("Research")
    assert result.returncode == 1
    assert "synthetic-secret" not in result.stdout + result.stderr
    assert "detail" not in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    assert len(calls) == 1


def test_tinyfish_key_with_line_break_never_leaks(tinyfish_cli):
    run, _reply, calls = tinyfish_cli
    result = run("Research", key="synthetic-secret\r\nX-Injected: 1")
    assert result.returncode == 1
    assert "synthetic-secret" not in result.stdout + result.stderr
    assert calls == []


def test_tinyfish_is_opt_in():
    from agent_web_search.registry import DEFAULT_PROVIDER_NAMES, PROVIDER_SPECS

    assert "tinyfish" in PROVIDER_SPECS
    assert "tinyfish" not in DEFAULT_PROVIDER_NAMES
