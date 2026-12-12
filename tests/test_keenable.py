from __future__ import annotations

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest


@pytest.fixture
def keenable_cli():
    calls = []
    reply = {"status": 200, "body": {"results": []}}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(
                {
                    "path": self.path,
                    "api_key": self.headers.get("X-API-Key"),
                    "title": self.headers.get("X-Keenable-Title"),
                    "authorization": self.headers.get("Authorization"),
                    "body": json.loads(
                        self.rfile.read(int(self.headers["Content-Length"]))
                    ),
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

    def run(*args, key=""):
        env = {
            **os.environ,
            "AGENT_WEB_SEARCH_PROVIDERS": "keenable",
            "KEENABLE_API_KEY": key,
            "AGENT_WEB_SEARCH_KEENABLE_ENDPOINT": (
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
    "results": [
        {
            "title": "Example",
            "url": "https://example.com",
            "snippet": "A short snippet",
            "published_at": "2026-12-01T00:00:00Z",
        },
        {"title": None, "url": "https://example.org/x", "snippet": None},
    ],
}


def test_keenable_cli_keyless_uses_public_endpoint(keenable_cli):
    run, reply, calls = keenable_cli
    reply["body"] = RESULTS
    result = run("How does Keenable search work?", "--max-results", "2")
    assert result.returncode == 0, result.stderr
    assert calls == [
        {
            "path": "/v1/search/public",
            "api_key": None,
            "title": "agent-web-search",
            "authorization": None,
            "body": {
                "query": "How does Keenable search work?",
                "max_results": 2,
                "disable_cards": True,
            },
        }
    ]
    assert json.loads(result.stdout)["providers"]["keenable"]["results"] == [
        {
            "title": "Example",
            "url": "https://example.com",
            "description": "A short snippet",
            "published_at": "2026-12-01T00:00:00Z",
        },
        {"url": "https://example.org/x"},
    ]


def test_keenable_cli_keyed_uses_api_key_and_time_range(keenable_cli):
    run, reply, calls = keenable_cli
    reply["body"] = RESULTS
    result = run("Latest research", "--time-range", "w", key="synthetic-secret")
    assert result.returncode == 0, result.stderr
    assert calls[0]["path"] == "/v1/search"
    assert calls[0]["api_key"] == "synthetic-secret"
    assert calls[0]["title"] is None
    assert calls[0]["authorization"] is None
    assert calls[0]["body"]["published_after"] == "7d"


@pytest.mark.parametrize(
    ("time_range", "expected"), [("d", "1d"), ("w", "7d"), ("m", "30d"), ("y", "365d")]
)
def test_keenable_cli_maps_time_ranges(keenable_cli, time_range, expected):
    run, _reply, calls = keenable_cli
    result = run("Research", "--time-range", time_range)
    assert result.returncode == 0, result.stderr
    assert calls[0]["body"]["published_after"] == expected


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
def test_keenable_cli_rejects_invalid_output(keenable_cli, body):
    run, reply, calls = keenable_cli
    reply["body"] = body
    result = run("Research")
    assert result.returncode == 1
    assert result.stdout == ""
    assert json.loads(result.stderr)["error"]["code"] == "all_providers_failed"
    assert len(calls) == 1


@pytest.mark.parametrize("status", [302, 401, 402, 429, 500])
def test_keenable_cli_http_failure_never_retries_or_leaks(keenable_cli, status):
    run, reply, calls = keenable_cli
    reply.update(status=status, body={"message": "synthetic-secret repr\\'detail"})
    result = run("Research", key="synthetic-secret")
    assert result.returncode == 1
    assert "synthetic-secret" not in result.stdout + result.stderr
    assert "detail" not in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    assert len(calls) == 1


def test_keenable_is_opt_in():
    from agent_web_search.registry import DEFAULT_PROVIDER_NAMES, PROVIDER_SPECS

    assert "keenable" in PROVIDER_SPECS
    assert "keenable" not in DEFAULT_PROVIDER_NAMES
