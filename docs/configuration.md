# Configuration & Deployment Reference

Runtime configuration for **Agent Web Search** is strictly environment-only. Settings are read when the CLI, MCP server, Python `SearchEngine`, Hermes plugin, or DSH child process starts — restart long-lived processes after changing environment variables.

See [`.env.example`](../.env.example) for a complete commented template of every supported variable.

---

## General Settings

| Variable | Default | Purpose |
| --- | --- | --- |
| `AGENT_WEB_SEARCH_PROVIDERS` | `ddgs,exa,parallel` | Comma-separated startup-enabled provider set |
| `AGENT_WEB_SEARCH_TIMEOUT` | `60` | Socket timeout (seconds) for a single upstream HTTP call. Multi-step providers multiply this budget: keyless Parallel makes up to 3 calls (worst case `3×`), and ARK may append a continuation call (worst case `2×`), so a full search can take up to `3 × AGENT_WEB_SEARCH_TIMEOUT` |
| `AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS` | `600` | Maximum character length for each result's `description` snippet (truncated cleanly on sentence or word boundaries; empty fields are omitted) |

Examples:

```bash
export AGENT_WEB_SEARCH_PROVIDERS="ddgs,exa,brave"
export AGENT_WEB_SEARCH_TIMEOUT="30"
```

```powershell
$env:AGENT_WEB_SEARCH_PROVIDERS = "ddgs,exa,brave"
$env:AGENT_WEB_SEARCH_TIMEOUT = "30"
```

---

## Outbound Proxy

Provider requests honor standard proxy environment variables, allowing a server in a restricted region to egress through an HTTP or SOCKS proxy you operate or trust with no application-specific code:

| Variable | Applies to | Purpose |
| --- | --- | --- |
| `HTTPS_PROXY` / `HTTP_PROXY` | All providers | Proxy URL such as `http://user:pass@proxy.example:3128` |
| `NO_PROXY` | All providers | Comma-separated hosts that bypass the proxy |
| `DDGS_PROXY` | DDGS only | Overrides the proxy for DDGS; also accepts `socks5h://…` |

```bash
export HTTPS_PROXY="http://proxy.example:3128"
```

> **Security note:** Provider API keys travel through the proxy inside the TLS tunnel, but the proxy operator can still observe destination hosts and log or block traffic. Only use a proxy you operate or trust; anonymous public proxy lists are not recommended. Proxies are server-side only — MCP tool arguments never select an egress proxy.

---

## HTTP Transport Settings (`agent-web-search-mcp --transport http`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `AGENT_WEB_SEARCH_MCP_TRANSPORT` | `stdio` | `stdio` or `http`; `--transport` overrides it |
| `AGENT_WEB_SEARCH_HTTP_HOST` | `0.0.0.0` | HTTP bind host for container deployments |
| `AGENT_WEB_SEARCH_HTTP_PORT` | `PORT` or `8000` | HTTP bind port; explicit value overrides platform `PORT` |
| `AGENT_WEB_SEARCH_AUTH_TOKEN` | — | Required HTTP Bearer Token, **at least 32 characters** |
| `AGENT_WEB_SEARCH_ALLOW_ANONYMOUS` | `false` | Explicitly disables HTTP auth for trusted networks or disposable demos |
| `AGENT_WEB_SEARCH_HTTP_ALLOWED_HOSTS` | — | Optional comma-separated `Host` header allowlist |
| `AGENT_WEB_SEARCH_HTTP_ALLOWED_ORIGINS` | — | Optional comma-separated `Origin` allowlist; requires allowed hosts |
| `AGENT_WEB_SEARCH_HTTP_LOG_LEVEL` | `info` | Uvicorn log level for the HTTP server |

HTTP settings remain environment-only; deployment descriptors do not introduce a second application configuration format.

---

## Remote MCP over Streamable HTTP & Cloud Deployment

Run the remote Streamable HTTP MCP server locally or on any container host:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
export AGENT_WEB_SEARCH_AUTH_TOKEN="<your-generated-token>"
agent-web-search-mcp --transport http
```

### Shared Deployment Contract

- `POST /mcp` — Stateless Streamable HTTP MCP endpoint (JSON responses, does not create `MCP-Session-Id`), protected by `Authorization: Bearer <AGENT_WEB_SEARCH_AUTH_TOKEN>`.
- `GET /healthz` — Unauthenticated health-check endpoint that never calls upstream search providers.

Remote MCP client configuration:

```json
{
  "mcpServers": {
    "agent-web-search": {
      "url": "https://your-deployment.example/mcp",
      "headers": {
        "Authorization": "Bearer <your-deployment-token>"
      }
    }
  }
}
```

### Platform Templates

All one-click platforms run the same ASGI/MCP HTTP application (`agent_web_search.mcp_http:create_http_app` or `agent-web-search-mcp --transport http`):

| Platform | Deployment Adapter | Notes |
| --- | --- | --- |
| **Vercel** | `pyproject.toml` `[tool.vercel]` (`agent_web_search.vercel:app`) | Serverless stateless ASGI function |
| **Railway** | `railway.toml` | Runs container/HTTP mode; set `AGENT_WEB_SEARCH_AUTH_TOKEN` |
| **Render** | `render.yaml` | Runs HTTP mode on platform `PORT` |
| **Zeabur** | `template.yaml` | Container template with pre-wired env descriptors |
| **Docker / Cloud Run / Fly.io / Koyeb** | `Dockerfile` | Standard container image listening on `$PORT` / `8000` |

Every public deployment must set `AGENT_WEB_SEARCH_AUTH_TOKEN` to at least 32 characters.

---

## Troubleshooting

- **`all_providers_failed`** — Every selected provider returned an error. MCP marks the call as a tool error; the CLI writes diagnostics to stderr and exits with code `1`. Check API keys, quotas, and network access. A single bounded retry may resolve a transient rate limit.
- **`agent-web-search` is not found** — Install `agent-web-search-mcp` with `pipx` or `pip`, then open a new shell so its scripts directory is on `PATH`.
- **HTTP 401 `invalid_token`** — Verify the `Authorization: Bearer …` header matches `AGENT_WEB_SEARCH_AUTH_TOKEN` (minimum 32 characters).
- **A provider is missing from a response** — Failed providers are omitted from successful responses when at least one other provider succeeds. The Python API exposes per-provider errors in `response.failed_provider_errors`.
- **Provider changes have no effect** — Provider settings are read once at startup; restart the CLI, MCP server, Hermes plugin, or DSH host after changing environment variables.
- **Providers return HTTP 403 or region errors** — Some upstreams restrict specific regions or datacenter IPs. Route traffic through a trusted proxy with `HTTPS_PROXY` (or `DDGS_PROXY` for DuckDuckGo); see [Outbound Proxy](#outbound-proxy).
- **MCP client times out before the tool returns** — `AGENT_WEB_SEARCH_TIMEOUT` bounds a single upstream HTTP call, not the whole search. Keyless Parallel issues up to 3 calls and ARK may append a continuation request, so the worst case is `3 × AGENT_WEB_SEARCH_TIMEOUT`; configure your MCP client's tool timeout accordingly.
