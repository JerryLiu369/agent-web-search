# Search Providers Reference

**Agent Web Search** exposes **19 independent search backends** behind one unified `web_search` contract. Providers are grouped by the type of capability they deliver:

- **1 Traditional Search Fallback:** `ddgs` (DuckDuckGo, keyless default).
- **8 Model-Native Grounding Providers:** `ark`, `codex_alpha`, `deepseek`, `gemini`, `grok`, `messages`, `responses`, `zhipu_chat_search` — return synthesized `answer` prose alongside cited `results`.
- **10 Agent Search APIs:** `exa`, `parallel` (both keyless defaults), `brave`, `context`, `keenable`, `perplexity`, `tavily`, `tinyfish`, `you`, `zhipu_web_search` — return structured, citation-friendly `results`.

> **Free, keyless defaults:** `ddgs`, `exa`, and `parallel` are enabled by default (`AGENT_WEB_SEARCH_PROVIDERS=ddgs,exa,parallel`) and work with zero API keys. Exa and Parallel automatically use their free MCP transports until an API key is provided.

---

## Provider Details

### 1. DDGS (`ddgs`)

DDGS uses DuckDuckGo via the `ddgs` Python dependency (installed automatically) and requires no API key or provider-specific environment variables. Optionally set `DDGS_PROXY` (supports `socks5h://…`) to override the proxy for DDGS only.

### 2. Exa (`exa`)

Exa supports both paid REST API and keyless free MCP modes.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `EXA_API_KEY` | No | Uses the paid Exa Search API when present |
| `EXA_MCP_URL` | No | Overrides the free MCP endpoint when no API key is set |
| `AGENT_WEB_SEARCH_EXA_ENDPOINT` | No | Overrides the paid Search API endpoint (`https://api.exa.ai/search`) |

Without `EXA_API_KEY`, Exa falls back to its free MCP endpoint on a best-effort basis. The paid API generally provides higher quota and reliability.

### 3. Parallel (`parallel`)

Parallel returns information-dense excerpts ranked for LLM context. One `parallel` provider automatically selects its transport:

- Without a key: uses Parallel's free Search MCP (`AGENT_WEB_SEARCH_PARALLEL_MCP_URL`).
- With `PARALLEL_API_KEY`: uses the paid Search REST API (`AGENT_WEB_SEARCH_PARALLEL_ENDPOINT`).

Both transports map `excerpts` into the common `description` field, so callers do not need to distinguish `parallel-free` from `parallel`. Parallel is enabled by default.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `PARALLEL_API_KEY` | No | Enables the paid API; omit to use the free MCP |
| `AGENT_WEB_SEARCH_PARALLEL_ENDPOINT` | No | Overrides paid REST endpoint (`https://api.parallel.ai/v1/search`) |
| `AGENT_WEB_SEARCH_PARALLEL_MCP_URL` | No | Overrides free MCP endpoint (`https://search.parallel.ai/mcp`) |

### 4. ARK (`ark`, Recommended)

Volcengine ARK uses model-backed search grounding through the Responses API. Add `ark` to `AGENT_WEB_SEARCH_PROVIDERS` after setting `ARK_API_KEY`.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `ARK_API_KEY` | Yes | One key, or multiple comma/newline-separated keys |
| `AGENT_WEB_SEARCH_ARK_MODELS` | No | Comma/newline-separated ARK model IDs; defaults to `glm-5-2-260617,doubao-seed-2-1-turbo-260628,deepseek-v4-flash-ga-260731` |
| `AGENT_WEB_SEARCH_ARK_ENDPOINT` | No | Custom ARK Responses endpoint override |

One model stays fixed; multiple models are selected round-robin for successive requests. When multiple ARK keys are configured, a key is rotated per request.

<details>
<summary><strong>Optional Volcengine collaboration rewards information</strong></summary>

Agent Web Search does not require participation in a rewards program. ARK users may optionally review the official [Volcengine Collaboration Rewards Program](https://www.volcengine.com/docs/82379/1391869?lang=zh). Quota, supported models, validity periods, and data-authorization terms can change; check the official terms before opting in.

</details>

### 5. Brave (`brave`)

| Variable | Required | Purpose |
| --- | :---: | --- |
| `BRAVE_SEARCH_API_KEY` | Yes | Brave Web Search API credential |
| `AGENT_WEB_SEARCH_BRAVE_ENDPOINT` | No | Custom Brave Search endpoint override |

Add `brave` to `AGENT_WEB_SEARCH_PROVIDERS` after providing the key.

### 6. Context (`context`)

Set `AGENT_WEB_SEARCH_PROVIDERS=context` to enable Context through CLI, MCP, Hermes, or Python.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `CONTEXT_DEV_API_KEY` | No (personal trials) / Yes (prod & DSH) | Enables query-relevant `Highlights` by default |
| `AGENT_WEB_SEARCH_CONTEXT_ENDPOINT` | No | Overrides API endpoint (`https://api.context.dev/v1/web/search`) |

- **Keyed vs. keyless behavior:** With `CONTEXT_DEV_API_KEY`, searches request query-relevant `Highlights`. Without a key, personal CLI or stdio sessions can try basic searches where snippets are labelled `Description:`. Keyless access is rate-limited and never billed; refused requests fail without retrying.
- **Production & DSH:** Always configure a key for server/production traffic and the DSH plugin (in DSH, enable the disabled Context row and configure its credential).
- **Query limits:** Queries must contain **1–500 characters**; `time_range` maps to native `freshness`. See [Context keyless limits](https://docs.context.dev/keyless.md).

### 7. Gemini (`gemini`)

| Variable | Required | Purpose |
| --- | :---: | --- |
| `GEMINI_API_KEY` | Yes | Google AI API credential |
| `AGENT_WEB_SEARCH_GEMINI_MODELS` | No | Comma/newline-separated Gemini model IDs; defaults to `gemini-3.7-flash` |
| `AGENT_WEB_SEARCH_GEMINI_ENDPOINT` | No | Custom Gemini Interactions endpoint override |

Gemini maps common result and time controls into best-effort prompt constraints. Multiple configured models rotate round-robin across successive requests.

### 8. Grok (`grok`)

| Variable | Required | Purpose |
| --- | :---: | --- |
| `XAI_API_KEY` | Yes | xAI API credential |
| `AGENT_WEB_SEARCH_GROK_MODELS` | No | Comma/newline-separated Grok model IDs; defaults to `grok-4.6` |
| `AGENT_WEB_SEARCH_GROK_ENDPOINT` | No | Custom xAI Responses endpoint override |

Multiple configured models rotate round-robin across successive requests. When Grok is enabled, the public tool schema adds `grok_search_mode`:

- `web_search` — searches the web (default).
- `x_search` — searches X with native date filters when available.
- `both` — exposes both server-side tools in one request and lets Grok choose (does not issue two separate model requests).

### 9. Codex Alpha (`codex_alpha`, Experimental)

Uses an API key and a complete endpoint implementing `/v1/alpha/search` (the provider does not append a path); it does not handle Codex OAuth tokens.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `AGENT_WEB_SEARCH_CODEX_ALPHA_ENDPOINT` | Yes | Complete Alpha Search endpoint URL |
| `AGENT_WEB_SEARCH_CODEX_ALPHA_API_KEY` | Yes | Gateway Bearer API key |
| `AGENT_WEB_SEARCH_CODEX_ALPHA_MODEL` | No | Model ID, default `gpt-5.6-luna` |

The provider sends a `search_query` command and returns standard web search results.

### 10. DeepSeek (`deepseek`)

Uses the official Anthropic-compatible Messages API and the native `web_search_20250305` server tool. Preserves the final model-generated text and maps only explicit `web_search_result` blocks into normalized results (a valid response may therefore have an `answer` with an empty `results` list).

| Variable | Required | Purpose |
| --- | :---: | --- |
| `DEEPSEEK_API_KEY` | Yes | DeepSeek API credential |
| `AGENT_WEB_SEARCH_DEEPSEEK_BASE_URL` | No | Anthropic API base URL; defaults to `https://api.deepseek.com/anthropic` (appends `/v1/messages`) |
| `AGENT_WEB_SEARCH_DEEPSEEK_MODELS` | No | Comma/newline-separated model IDs; defaults to `deepseek-v4-flash` |

### 11. Perplexity (`perplexity`)

Uses Perplexity's native structured Search API (`results` rows rather than Sonar prose; OpenRouter compatibility is outside scope).

| Variable | Required | Purpose |
| --- | :---: | --- |
| `PERPLEXITY_API_KEY` | Yes | Perplexity Search API credential |
| `AGENT_WEB_SEARCH_PERPLEXITY_ENDPOINT` | No | Custom Perplexity Search endpoint override |

### 12. Tavily (`tavily`)

| Variable | Required | Purpose |
| --- | :---: | --- |
| `TAVILY_API_KEY` | Yes | Tavily Search API credential |
| `AGENT_WEB_SEARCH_TAVILY_ENDPOINT` | No | Custom Tavily Search endpoint override |

### 13. You.com (`you`)

Merges You.com's unified `web` and `news` sections, deduplicates URLs, and applies `max_results` to the combined list.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `YDC_API_KEY` | Yes | You.com Search API credential |
| `AGENT_WEB_SEARCH_YOU_ENDPOINT` | No | Custom You.com Search endpoint override |

### 14. Zhipu Web Search (`zhipu_web_search`)

Uses the China standalone Web Search API (`POST {base_url}/api/paas/v4/web_search`) and returns structured search rows. Separate from `zhipu_chat_search` with no implicit fallback between them.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `ZHIPU_WEB_SEARCH_API_KEY` | Yes | Zhipu Web Search API credential |
| `AGENT_WEB_SEARCH_ZHIPU_WEB_SEARCH_BASE_URL` | No | China API base URL; defaults to `https://open.bigmodel.cn` |

### 15. Zhipu Chat Search (`zhipu_chat_search`)

Uses the China GLM Chat Completions API (`POST {base_url}/api/paas/v4/chat/completions`) with native web search. Returns the model answer plus explicit top-level search rows (URLs mentioned only in answer prose are not promoted to citations). Separate from `zhipu_web_search` with no API/Chat fallback.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `ZHIPU_CHAT_SEARCH_API_KEY` | Yes | Zhipu Chat Search API credential |
| `AGENT_WEB_SEARCH_ZHIPU_CHAT_BASE_URL` | No | China API base URL; defaults to `https://open.bigmodel.cn` |
| `AGENT_WEB_SEARCH_ZHIPU_CHAT_MODELS` | No | Comma/newline-separated GLM model IDs; defaults to `glm-5.3-flash` |

### 16. Responses (`responses`)

Generic OpenAI Responses API client for gateways exposing server-side web search at `POST {base_url}/responses` (or `/v1/responses` when `base_url` has no `/v1` suffix). Traverses the `output` array, maps `web_search_call` action sources and `url_citation` annotations into normalized `results`, resolves Vertex AI grounding redirect URLs, and preserves `answer`. A response with only a message and no URLs keeps `answer`, returns empty `results`, and marks `searched=false`.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `AGENT_WEB_SEARCH_RESPONSES_API_KEY` | Yes | Bearer credential; falls back to `OPENAI_API_KEY` |
| `AGENT_WEB_SEARCH_RESPONSES_BASE_URL` | No | Base URL; defaults to `https://api.openai.com/v1` |
| `AGENT_WEB_SEARCH_RESPONSES_ENDPOINT` | No | Complete endpoint URL override |
| `AGENT_WEB_SEARCH_RESPONSES_MODELS` | No | Comma/newline-separated model IDs; defaults to `gpt-5-mini` |
| `AGENT_WEB_SEARCH_RESPONSES_TOOL_TYPE` | No | Search tool type; defaults to `web_search` |
| `AGENT_WEB_SEARCH_RESPONSES_REASONING_EFFORT` | No | Reasoning effort (`low`, `medium`, `high`) sent as `reasoning: {"effort": "<value>"}`; omitted when unset |
| `AGENT_WEB_SEARCH_RESPONSES_TIMEOUT` | No | Per-request timeout (seconds); overrides `AGENT_WEB_SEARCH_TIMEOUT` |

### 17. Messages (`messages`)

Generic Anthropic Messages API client for gateways exposing server-side web search at `POST {base_url}/v1/messages`. Traverses the `content` array, maps `web_search_tool_result` / `web_search_result` blocks into normalized `results`, backfills missing titles from citations or the result domain, and preserves `answer`. A response with only text and no URLs keeps `answer`, returns empty `results`, and marks `searched=false`.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `AGENT_WEB_SEARCH_MESSAGES_API_KEY` | Yes | `x-api-key` credential |
| `AGENT_WEB_SEARCH_MESSAGES_BASE_URL` | No | Base URL; defaults to `https://api.anthropic.com` (appends `/v1/messages`) |
| `AGENT_WEB_SEARCH_MESSAGES_ENDPOINT` | No | Complete endpoint URL override (priority over base URL) |
| `AGENT_WEB_SEARCH_MESSAGES_MODELS` | No | Comma/newline-separated model IDs; defaults to `claude-3-7-sonnet-20250219,claude-3-5-haiku-20241022` |
| `AGENT_WEB_SEARCH_MESSAGES_TOOL_TYPE` | No | Search tool type; defaults to `web_search_20250305` |
| `AGENT_WEB_SEARCH_MESSAGES_TOOL_NAME` | No | Search tool name; defaults to `web_search` |
| `AGENT_WEB_SEARCH_MESSAGES_TIMEOUT` | No | Per-request timeout (seconds); overrides `AGENT_WEB_SEARCH_TIMEOUT` |

### 18. Keenable (`keenable`)

Set `AGENT_WEB_SEARCH_PROVIDERS=keenable` (or add it to the list) to enable Keenable through CLI, MCP, Hermes, or Python. It is opt-in; the default providers do not change.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `KEENABLE_API_KEY` | No | Switches from the free keyless endpoint (`/v1/search/public`) to `/v1/search` with `X-API-Key` |
| `AGENT_WEB_SEARCH_KEENABLE_ENDPOINT` | No | Overrides the API origin (`https://api.keenable.ai`) |

- **Keyless behavior:** Without a key, requests go to Keenable's free keyless endpoint and send `X-Keenable-Title: agent-web-search`, which Keenable asks keyless clients to set. Keyless calls are limited per IP address; see [Keenable rate limits](https://docs.keenable.ai/rate-limits).
- **Results:** `title`, `url`, bounded `snippet` text as `description`, and `published_at` when Keenable knows it. Result cards are turned off so URLs stay real.
- **Data policy:** queries are sent to `api.keenable.ai`; on Keenable's default data policy, requests are logged with or without a key (see [data privacy](https://docs.keenable.ai/data-privacy)).

### 19. TinyFish (`tinyfish`)

Set `AGENT_WEB_SEARCH_PROVIDERS=tinyfish` (or add it to the list) to enable TinySearch, TinyFish's web search API, through CLI, MCP, Hermes, or Python. It is opt-in; the default providers do not change.

| Variable | Required | Purpose |
| --- | :---: | --- |
| `TINYFISH_API_KEY` | Yes | Sent as `X-API-Key` |
| `AGENT_WEB_SEARCH_TINYFISH_ENDPOINT` | No | Overrides the API URL (`https://api.search.tinyfish.ai`) |

- **Request:** one `GET` with `query` (1-2,000 characters) and, for `time_range`, `recency_minutes` (1,440 / 10,080 / 43,200 / 525,600). Location and language are left unset, so TinySearch defaults to `US` and `en`. Requests send `X-TF-Client-Name: agent-web-search` to identify the integration.
- **Results:** `title`, `url`, bounded `snippet` text as `description`, and `date` as `published_at` when it is an ISO date (relative dates such as "1 week ago" are dropped). TinySearch has no result-count parameter, so one page is requested and cut to `max_results`.
- **Data policy:** queries are sent to `api.search.tinyfish.ai` with your key; TinyFish may log queries and use them to improve its service.

---

## Common Search Controls Mapping

Each provider maps shared controls (`max_results` and `time_range`) to its native API when supported and ignores unsupported controls. Prompt-based controls are best-effort and not strict guarantees.

| Provider | `max_results` | `time_range` (`d`/`w`/`m`/`y`) |
| --- | --- | --- |
| **DDGS** | Native `max_results` | Native `timelimit` |
| **Exa** | Native result count | Native publish date |
| **Parallel** | REST: native `max_results`; keyless MCP: client cap (`results[:max_results]`) | Ignored |
| **ARK** | Native `limit` | Prompt constraint |
| **Brave** | Native `count` | Native `freshness` |
| **Context** | Native `numResults` | Native `freshness` |
| **Keenable** | Native `max_results` | Native `published_after` |
| **Gemini** | Prompt constraint | Prompt constraint |
| **Grok** | Prompt constraint | Prompt; X Search also uses native dates |
| **Codex Alpha** | Local result truncation | Ignored |
| **DeepSeek** | Local search-result truncation | Prompt constraint |
| **Messages** | Local deduplication and cap | Prompt constraint |
| **Perplexity** | Native `max_results` | Native recency filter |
| **Tavily** | Native `max_results` | Native `time_range` |
| **TinyFish** | Local cap (one page) | Native `recency_minutes` |
| **You.com** | Native `count`, combined cap | Native `freshness` |
| **Zhipu Web Search** | Native `count`, local deduplication and cap | Native recency filter |
| **Zhipu Chat Search** | Native `count`, local deduplication and cap | Native recency filter |
| **Responses** | Local deduplication and cap | Prompt constraint |
