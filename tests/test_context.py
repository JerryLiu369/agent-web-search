from __future__ import annotations

import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest


@pytest.fixture
def context_cli():
    calls = []
    reply = {"status": 200, "body": {"results": []}}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            calls.append(
                {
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
            "AGENT_WEB_SEARCH_PROVIDERS": "context",
            "CONTEXT_DEV_API_KEY": key,
            "AGENT_WEB_SEARCH_CONTEXT_ENDPOINT": (
                f"http://127.0.0.1:{server.server_port}/search"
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


def test_context_cli_keyless_description(context_cli):
    run, reply, calls = context_cli
    reply["body"] = {
        "results": [
            {
                "title": "Example",
                "url": "https://example.com",
                "description": "Basic description",
            }
        ]
    }
    result = run("How does Context search work?", "--max-results", "2")
    assert result.returncode == 0, result.stderr
    assert calls == [
        {
            "authorization": None,
            "body": {"query": "How does Context search work?", "numResults": 2},
        }
    ]
    assert json.loads(result.stdout)["providers"]["context"]["results"] == [
        {
            "title": "Example",
            "url": "https://example.com",
            "description": "Description: Basic description",
        }
    ]


def test_context_cli_keyed_highlights_and_freshness(context_cli):
    run, reply, calls = context_cli
    reply["body"] = {
        "results": [
            {
                "title": "Example",
                "url": "https://example.com",
                "description": "Fallback",
                "highlights": {"code": "SUCCESS", "highlights": ["Relevant passage"]},
            }
        ]
    }
    result = run("Latest research", "--time-range", "w", key="synthetic-secret")
    assert result.returncode == 0, result.stderr
    assert calls[0]["authorization"] == "Bearer synthetic-secret"
    assert calls[0]["body"]["freshness"] == "last_week"
    assert calls[0]["body"]["highlightsOptions"]["enabled"] is True
    assert (
        json.loads(result.stdout)["providers"]["context"]["results"][0]["description"]
        == "Relevant passage"
    )


@pytest.mark.parametrize(
    "highlights",
    [
        None,
        {"code": "FAILED", "highlights": ["bad"]},
        {"code": "SUCCESS", "highlights": []},
    ],
)
def test_context_cli_failed_highlights_label_description(context_cli, highlights):
    run, reply, _calls = context_cli
    reply["body"] = {
        "results": [
            {
                "url": "https://example.com",
                "description": "Fallback",
                "highlights": highlights,
            }
        ]
    }
    result = run("Research", key="synthetic-secret")
    assert result.returncode == 0, result.stderr
    assert (
        json.loads(result.stdout)["providers"]["context"]["results"][0]["description"]
        == "Description: Fallback"
    )


@pytest.mark.parametrize(
    "body",
    [
        None,
        [],
        {},
        {"results": None},
        {"results": {}},
        {"results": [], "partial": True},
        {"results": [{"url": 23}]},
        b"not json",
        b"x" * (2 * 1024 * 1024 + 1),
    ],
)
def test_context_cli_rejects_invalid_output(context_cli, body):
    run, reply, calls = context_cli
    reply["body"] = body
    result = run("Research")
    assert result.returncode == 1
    assert result.stdout == ""
    assert json.loads(result.stderr)["error"]["code"] == "all_providers_failed"
    assert len(calls) == 1


@pytest.mark.parametrize("status", [302, 401, 402, 403, 429, 500])
def test_context_cli_http_failure_never_retries_or_leaks(context_cli, status):
    run, reply, calls = context_cli
    reply.update(status=status, body={"message": "synthetic-secret repr\\'detail"})
    result = run("Research", key="synthetic-secret")
    assert result.returncode == 1
    assert "synthetic-secret" not in result.stdout + result.stderr
    assert "detail" not in result.stdout + result.stderr
    assert "Traceback" not in result.stderr
    assert len(calls) == 1


def test_context_cli_empty_success_and_limits(context_cli):
    run, _reply, calls = context_cli
    result = run("Research")
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["providers"]["context"]["results"] == []
    result = run("界" * 501)
    assert result.returncode == 1
    assert len(calls) == 1


def test_context_cli_keyless_preserves_requested_constraints(context_cli):
    run, _reply, calls = context_cli
    result = run("Research", "--time-range", "w", "--max-results", "11")
    assert result.returncode == 0, result.stderr
    assert calls == [
        {
            "authorization": None,
            "body": {"query": "Research", "numResults": 11, "freshness": "last_week"},
        }
    ]
