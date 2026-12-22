<!-- mcp-name: io.github.JerryLiu369/agent-web-search -->

<div align="center">

<h1>Agent Web Search</h1>

<p>
  <strong>Multi-provider web search CLI, MCP server, Python library, and native agent plugin.</strong><br>
  19 independent model-native grounding &amp; search backends behind one unified <code>web_search</code> contract — zero vendor lock-in, keyless defaults (<code>ddgs</code>, <code>exa</code>, <code>parallel</code>).
</p>

**English** | [简体中文](https://github.com/JerryLiu369/agent-web-search/blob/main/README.zh-CN.md)

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyPI](https://img.shields.io/pypi/v/agent-web-search-mcp.svg)](https://pypi.org/project/agent-web-search-mcp/)
[![CI](https://github.com/JerryLiu369/agent-web-search/actions/workflows/ci.yml/badge.svg)](https://github.com/JerryLiu369/agent-web-search/actions/workflows/ci.yml)
[![MCP 2.x](https://img.shields.io/badge/MCP-2.x-6C47FF)](https://modelcontextprotocol.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/JerryLiu369/agent-web-search/blob/main/LICENSE)

<p><strong>One-Click Remote Streamable HTTP MCP</strong></p>

<p>
  <a href="https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2FJerryLiu369%2Fagent-web-search&amp;env=AGENT_WEB_SEARCH_AUTH_TOKEN"><img alt="Deploy with Vercel" src="https://vercel.com/button" height="30"></a>
  <a href="https://railway.com/new/template?template=https%3A%2F%2Fgithub.com%2FJerryLiu369%2Fagent-web-search&amp;envs=AGENT_WEB_SEARCH_AUTH_TOKEN"><img alt="Deploy on Railway" src="https://railway.com/button.svg" height="30"></a>
  <a href="https://render.com/deploy?repo=https://github.com/JerryLiu369/agent-web-search"><img alt="Deploy to Render" src="https://render.com/images/deploy-to-render-button.svg" height="30"></a>
  <a href="https://zeabur.com/templates/8MQZG0?referralCode=JerryLiu369"><img alt="Deploy on Zeabur" src="https://zeabur.com/button.svg" height="30"></a>
</p>

[Quickstart](#30-second-quickstart) · [Why Agent Web Search](#why-agent-web-search) · [19 Providers](#19-providers) · [Contract](#unified-contract) · [FAQ](#faq)
<br>
[Providers Guide](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/providers.md) · [Configuration & Proxy](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md) · [Architecture](https://github.com/JerryLiu369/agent-web-search/blob/main/ARCHITECTURE.md) · [Changelog](https://github.com/JerryLiu369/agent-web-search/blob/main/CHANGELOG.md) · [Contributing](https://github.com/JerryLiu369/agent-web-search/blob/main/CONTRIBUTING.md)

</div>

> **For AI Agents:** Try immediately with `uvx --from agent-web-search-mcp agent-web-search "<question>"` or install with `pipx install agent-web-search-mcp`. Shell-capable agents should follow [`SKILL.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/skills/agent-web-search/SKILL.md) (CLI pathway only); machine-readable indexes live at [`llms.txt`](https://github.com/JerryLiu369/agent-web-search/blob/main/llms.txt) and [`llms-full.txt`](https://github.com/JerryLiu369/agent-web-search/blob/main/llms-full.txt).

<p align="center">
  <img src="https://raw.githubusercontent.com/JerryLiu369/agent-web-search/main/docs/assets/architecture.png" alt="Agent Web Search Architecture: 4 Integration Surfaces -> Unified Search Core -> 18 Independent Backends" width="100%">
</p>

---

## 30-Second Quickstart

**Requirements:** Python `>=3.10`. Default providers (`ddgs`, `exa`, `parallel`) work out of the box with **zero API keys**.

### 1. CLI (Zero-install or persistent)

```bash
# Instant try without modifying your environment
uvx --from agent-web-search-mcp agent-web-search "What changed in the latest OpenAI Codex CLI?"

# Or install once globally and run directly
pipx install agent-web-search-mcp
agent-web-search --version
agent-web-search "What changed in the latest OpenAI Codex CLI?" --max-results 5
```

### 2. Connect Your Agent (Pick One Integration)

| Integration | Client / Environment | Setup Command |
| :--- | :--- | :--- |
| **CLI + Skill** *(Recommended)* | Claude Code, Codex CLI, OpenCode, Hermes | `npx skills add JerryLiu369/agent-web-search --skill agent-web-search` |
| **MCP (Stdio)** | Codex CLI, Claude Code, Cursor, Cline, Roo Code | `codex mcp add agent-web-search -- agent-web-search-mcp` *(or `claude mcp add ...`)* |
| **MCP (HTTP)** | Remote Streamable HTTP (`POST /mcp`, `/healthz`) | `AGENT_WEB_SEARCH_AUTH_TOKEN="<32+-char-token>" agent-web-search-mcp --transport http` |
| **Hermes Plugin** | Native Hermes `web_search` override | `pip install 'ddgs>=9.0' && hermes plugins install JerryLiu369/agent-web-search --no-enable && hermes plugins enable agent-web-search --allow-tool-override` |
| **DSH Plugin** | DeepSeek Harness (desktop & CLI) | `dsh plugin --profile <profile> add github:JerryLiu369/agent-web-search && python -m pip install agent-web-search-mcp` |

<details>
<summary><strong>Generic MCP JSON configuration (Cursor, Cline, Roo Code, Claude Desktop, OpenCode)</strong></summary>

```json
{
  "mcpServers": {
    "agent-web-search": {
      "command": "agent-web-search-mcp",
      "args": []
    }
  }
}
```

For remote HTTPS MCP clients, DSH setup details ([`integrations/dsh/docs/INSTALL.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/integrations/dsh/docs/INSTALL.md)), and `HTTPS_PROXY` configuration, see [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md).

</details>

### 3. Python API

```python
from agent_web_search import SearchEngine, SearchRequest

engine = SearchEngine()  # reads AGENT_WEB_SEARCH_* env vars at construction
response = engine.search(
    SearchRequest(
        query="What are the latest changes to the MCP specification?",
        max_results=5,
        time_range="m",
    )
)
for name, provider in response.providers.items():
    print(name, provider.searched, len(provider.results))
```

---

## Why Agent Web Search

Unlike traditional SERP metasearch wrappers that scrape Google/Bing/Baidu HTML with keyword fragments, Agent Web Search aggregates **model-native grounding** and **agent-oriented search APIs** built for complete natural-language questions.

| Dimension | Agent Web Search | Single-Vendor Search MCP | Traditional SERP Metasearch |
| :--- | :--- | :--- | :--- |
| **Backends & lock-in** | **19 independent backends** (8 grounding + 11 search/agent APIs); zero lock-in | Locked to 1 vendor API & pricing | Scrapes HTML SERPs; brittle against bot walls |
| **Zero-config vs BYOK** | Keyless defaults (`ddgs`, `exa`, `parallel`) + BYOK grounding & APIs | Requires vendor key or fixed tier | Keyless, frequently blocked on datacenter IPs |
| **Integration surface** | CLI + Agent Skill (no daemon), stdio/HTTP MCP, Python API, Hermes & DSH plugins | Usually MCP-only or single client | Usually MCP-only |
| **Output format** | Minimal JSON: bounded snippets (`600` chars), empty fields omitted, Vertex URLs resolved | Vendor-verbose payload or prose only | Raw SERP snippets without grounding answers |
| **Failure isolation** | Concurrent execution; partial failures omitted, `all_providers_failed` only if all fail | Single point of failure | Silent empty lists or scraper errors |

In our [measured benchmark](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/benchmark-2026-09-06.md) and [head-to-head comparison vs. open-webSearch](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/benchmark-vs-open-websearch-2026-09-06.md), semantic/API backends returned in `0.3–1.9s` while grounding resolved official government sources with citations where conventional SERP scraping returned zero official domains.

---

## 19 Providers

Select startup providers via `AGENT_WEB_SEARCH_PROVIDERS` (comma-separated). Default: **`ddgs,exa,parallel`** (all keyless).

### Model-Native Grounding (8)

Return synthesized `answer` prose alongside cited `results`.

| ID | Backend / Surface | Credential Env Var | Default |
| :--- | :--- | :--- | :---: |
| **`ark`** *(Recommended)* | [Volcengine Ark](https://www.volcengine.com/product/ark) Doubao Responses grounding | `ARK_API_KEY` | Opt-in |
| **`responses`** | Generic OpenAI Responses API gateway (`POST {base_url}/responses`) | `AGENT_WEB_SEARCH_RESPONSES_API_KEY` / `OPENAI_API_KEY` | Opt-in |
| **`messages`** | Generic Anthropic Messages API gateway (`POST {base_url}/v1/messages`) | `AGENT_WEB_SEARCH_MESSAGES_API_KEY` | Opt-in |
| **`gemini`** | [Google AI](https://ai.google.dev/gemini-api/docs/google-search) Gemini Search grounding | `GEMINI_API_KEY` | Opt-in |
| **`grok`** | [xAI](https://docs.x.ai/docs/guides/tools/overview) Grok Web Search & X Search | `XAI_API_KEY` | Opt-in |
| **`deepseek`** | [DeepSeek API](https://api-docs.deepseek.com/) Anthropic Messages web search | `DEEPSEEK_API_KEY` | Opt-in |
| **`zhipu_chat_search`** | [Zhipu AI](https://open.bigmodel.cn/) GLM Chat native web search | `ZHIPU_CHAT_SEARCH_API_KEY` | Opt-in |
| **`codex_alpha`** *(Experimental)* | Alpha Search-compatible `/v1/alpha/search` gateway | `AGENT_WEB_SEARCH_CODEX_ALPHA_API_KEY` | Opt-in |

### Search & Agent APIs (11)

Return structured, citation-ready `results` rows.

| ID | Backend / Surface | Credential Env Var | Default |
| :--- | :--- | :--- | :---: |
| **`ddgs`** | [DuckDuckGo](https://duckduckgo.com) conventional search fallback | **Free · no key required** | **Yes** |
| **`exa`** | [Exa](https://exa.ai) Semantic Search API or free MCP fallback | **Free without key** · optional `EXA_API_KEY` | **Yes** |
| **`parallel`** | [Parallel](https://parallel.ai) Context Search API or free MCP fallback | **Free without key** · optional `PARALLEL_API_KEY` | **Yes** |
| **`context`** *(New)* | [Context](https://context.dev) Search API (keyed query-relevant Highlights) | `CONTEXT_DEV_API_KEY` *(optional personal trial)* | Opt-in |
| **`keenable`** *(New)* | [Keenable](https://keenable.ai) Search API (free keyless endpoint, optional key) | **Free without key** · optional `KEENABLE_API_KEY` | Opt-in |
| **`brave`** | [Brave Search](https://brave.com/search/api/) structured Web Search API | `BRAVE_SEARCH_API_KEY` | Opt-in |
| **`perplexity`** | [Perplexity API](https://www.perplexity.ai/api-platform) structured Search API | `PERPLEXITY_API_KEY` | Opt-in |
| **`tavily`** | [Tavily](https://tavily.com) Agent Search API | `TAVILY_API_KEY` | Opt-in |
| **`tinyfish`** | [TinySearch](https://docs.tinyfish.ai/tinysearch) by TinyFish, web search API | `TINYFISH_API_KEY` | Opt-in |
| **`you`** | [You.com API](https://you.com/platform/api) unified web & news Search API | `YDC_API_KEY` | Opt-in |
| **`zhipu_web_search`** | [Zhipu AI](https://open.bigmodel.cn/) standalone Web Search API | `ZHIPU_WEB_SEARCH_API_KEY` | Opt-in |

Full per-provider options, model pools, endpoint overrides, and `max_results`/`time_range` mappings live in [`docs/providers.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/providers.md) and [`.env.example`](https://github.com/JerryLiu369/agent-web-search/blob/main/.env.example).

---

## Unified Contract

Every interface exposes the same `web_search` inputs and minimal normalized JSON response:

| Field / Flag | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `query` / `QUERY` | string (1–4,000 chars) | *required* | Complete natural-language search question |
| `providers` / `--provider` | string array | all enabled | Narrow request to startup-enabled providers |
| `max_results` / `--max-results` | integer (1–20) | `5` | Desired maximum results per provider |
| `time_range` / `--time-range` | `d` \| `w` \| `m` \| `y` | — | Past day, week, month, or year |
| `grok_search_mode` / `--grok-search-mode` | `web_search` \| `x_search` \| `both` | `web_search` | Exposed only when `grok` is enabled |

```json
{
  "query": "What GPU kernel generation papers were published in the past month?",
  "max_results": 5,
  "time_range": "m",
  "providers": ["ddgs", "exa"]
}
```

### Normalized Response & Failure Format

Each succeeding backend appears under `providers` with normalized `results[]` (`title`, `url`, `description` bounded to `600` chars by default, plus optional `published_at` and `author`), and optional `answer` for model-native grounding. Empty fields are omitted:

```json
{
  "query": "What GPU kernel generation papers were published in the past month?",
  "providers": {
    "exa": {
      "results": [
        {
          "title": "Example paper",
          "url": "https://example.com/paper",
          "description": "Normalized snippet bounded to 600 chars...",
          "published_at": "2026-11-28"
        }
      ]
    }
  }
}
```

If **every** selected provider fails, MCP returns a tool error and the CLI writes `all_providers_failed` to stderr with exit code `1`:

```json
{
  "error": {
    "code": "all_providers_failed",
    "message": "All enabled search providers failed. Check provider configuration, credentials, quotas, and network access.",
    "provider_errors": { "ddgs": "RuntimeError: rate limited" }
  },
  "query": "What GPU kernel generation papers were published in the past month?"
}
```

---

## Configuration at a Glance

Configuration is environment-only and read at process startup. See [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md) and [`.env.example`](https://github.com/JerryLiu369/agent-web-search/blob/main/.env.example) for the complete reference.

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `AGENT_WEB_SEARCH_PROVIDERS` | `ddgs,exa,parallel` | Comma-separated startup-enabled provider IDs |
| `AGENT_WEB_SEARCH_TIMEOUT` | `60` | Per-call upstream HTTP timeout in seconds (multi-step up to `3×`) |
| `AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS` | `600` | Maximum length for each `description` snippet |
| `HTTPS_PROXY` / `HTTP_PROXY` / `NO_PROXY` | — | Standard outbound proxy routing for all providers |
| `DDGS_PROXY` | — | Proxy override for DDGS only (supports `socks5h://…`) |
| `AGENT_WEB_SEARCH_AUTH_TOKEN` | — | Required HTTP Bearer token (>= 32 chars) for `--transport http` |

---

## FAQ

- **What is Agent Web Search?**
  An open-source web search layer for AI agents exposing one `web_search` tool across CLI, MCP (stdio & Streamable HTTP), Python API, Hermes, and DSH across 19 independent grounding and search backends.
- **Should I use CLI + Skill or MCP?**
  If your agent already has a shell (Claude Code, Codex CLI, OpenCode, Hermes), **CLI + Skill** requires zero daemon or JSON config. Use **MCP** (`agent-web-search-mcp`) for typed tool discovery, IDE clients (Cursor, Cline), or remote HTTPS deployments.
- **Can I run it completely free without API keys?**
  Yes. The default startup set (`ddgs`, `exa`, `parallel`) works with zero keys; `exa` and `parallel` use their free MCP transports until you supply an API key.
- **How is it different from a Google/Bing metasearch MCP?**
  Metasearch wrappers scrape conventional SERPs and frequently hit datacenter bot walls. Agent Web Search combines agent-ready search APIs with model-native grounding that returns synthesized `answer` prose and verified citations.
- **Can I use my own OpenAI/Anthropic gateway or outbound proxy?**
  Yes. The `responses` and `messages` providers target any compatible gateway, and standard `HTTPS_PROXY` / `HTTP_PROXY` / `NO_PROXY` / `DDGS_PROXY` env vars work out of the box. See [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md).
- **Can I host it as a remote MCP server?**
  Yes. `agent-web-search-mcp --transport http` serves stateless Streamable HTTP at `POST /mcp` with Bearer-token authentication (`AGENT_WEB_SEARCH_AUTH_TOKEN`, >= 32 chars) and public `GET /healthz`.
- **Does it collect telemetry or accept keys in tool calls?**
  No. There is zero telemetry, no shared key service, and credentials are strictly read from server-side environment variables.

---

## Documentation & Development

- [`docs/providers.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/providers.md) — Detailed settings, model pools, and control mappings for all 19 providers
- [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md) — General env vars, outbound proxies, HTTP deployment, and troubleshooting
- [`ARCHITECTURE.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/ARCHITECTURE.md) & [`AGENTS.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/AGENTS.md) — Architectural design truth and non-negotiable invariants
- [`CONTRIBUTING.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/CONTRIBUTING.md) — Full contributor guide and checklist for adding a new provider
- [`CHANGELOG.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/CHANGELOG.md) · [`SECURITY.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/SECURITY.md) · [`LICENSE`](https://github.com/JerryLiu369/agent-web-search/blob/main/LICENSE) (MIT)

```bash
git clone https://github.com/JerryLiu369/agent-web-search.git && cd agent-web-search
uv venv && uv pip install -e '.[dev]' && pytest -q && ruff check . && npm test
```
