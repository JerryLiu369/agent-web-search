# Contributing to Agent Web Search

Contributions are welcome! Before making changes to transports, configuration, authentication, deployment, providers, or tool schemas, read [`AGENTS.md`](AGENTS.md) and [`ARCHITECTURE.md`](ARCHITECTURE.md).

## Core Invariants

1. **Single search core:** Keep one `SearchEngine` and one shared MCP server definition. Adapters (CLI, stdio MCP, HTTP MCP, Hermes plugin, DSH bridge) must stay thin.
2. **Transport parity:** `agent-web-search-mcp` stdio and `--transport http` must share the exact same tool schema, normalized response shape, and error semantics (`all_providers_failed`, `invalid_arguments`).
3. **Environment-only config & secrets:** Never introduce an application config file or accept provider API keys as MCP tool arguments.
4. **Test & lint hygiene:** Keep Python tests, Ruff lint/formatting, DSH Node tests, and wheel packaging checks green in the same change.

## Local Development Setup

### Using `uv` (recommended)

```bash
git clone https://github.com/JerryLiu369/agent-web-search.git
cd agent-web-search
uv venv
uv pip install -e '.[dev]'
```

### Using standard `venv` + `pip`

```bash
python -m venv .venv
source .venv/bin/activate   # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e '.[dev]'
```

### Node.js dependencies (for DSH plugin tests)

```bash
npm install --no-package-lock
```

## Running the Full Verification Suite

Run the same checks enforced by `.github/workflows/ci.yml`:

```bash
# Python unit & contract tests
pytest -q

# Ruff lint & format check
ruff check .
ruff format --check .

# DeepSeek Harness (DSH) Node 20+ tests
npm test

# Package build sanity check (clean dist/ and *.egg-info/ afterwards)
python -m build
```

If formatting fails, run `ruff format .` before committing.

## How to Add a New Search Provider

Adding a backend touches both the Python core and thin adapter metadata. Follow this checklist (modeled on PR [#16](https://github.com/JerryLiu369/agent-web-search/pull/16)):

1. **Provider implementation (`agent_web_search/providers/<name>.py`):**
   - Subclass `Provider` (`agent_web_search/providers/base.py`) with a unique lowercase `name`.
   - Implement `search(self, request: SearchRequest) -> ProviderResponse`.
   - Normalize snippets with `clean_snippet(...)`, validate URLs, enforce bounded response sizes/timeouts, and sanitize HTTP/network failures with `http_error` / `exception_error` so credentials or raw upstream error bodies never leak.
2. **Package export (`agent_web_search/providers/__init__.py`):**
   - Import and expose the new provider class in `__all__`.
3. **Registry (`agent_web_search/registry.py`):**
   - Add a `ProviderSpec` entry to `PROVIDER_SPECS`. Keep `DEFAULT_PROVIDER_NAMES` untouched unless explicitly approved (`ddgs`, `exa`, `parallel` remain keyless defaults).
4. **Environment & manifests:**
   - `.env.example`: document the provider's credential and optional endpoint/model env vars.
   - `plugin.yaml`: add every new env var to `optional_env` (`tests/test_extension_metadata.py` enforces that every `.env.example` variable appears here).
   - `server.json`: add the primary credential/config env vars to `packages[0].environmentVariables`.
5. **Agent Skill contract (`skills/agent-web-search/SKILL.md`):**
   - Document the provider ID and its `credential_env` (`tests/test_skill_contract.py` fails if any registered provider or credential env var is missing).
6. **DeepSeek Harness (DSH) integration (`integrations/dsh/`):**
   - `integrations/dsh/lib/defaults.js`: update `PROVIDER_KINDS`, `KIND_LABEL`, `KIND_CREDENTIAL_REF`, `KIND_DEFAULT_BASE_URL`, `DEFAULT_QUEUE` (ship opt-in providers with `enabled: false`), and `MODEL_ENV` / `KIND_DEFAULT_MODELS` if model-backed.
   - `integrations/dsh/lib/client.js`: keep the browser-side mirrored provider tables in sync with `defaults.js`.
   - `integrations/dsh/lib/bridge.js`: map any provider-specific credential, endpoint, or model env vars cleanly in the isolated child environment.
7. **Tests (offline, mocked/local fake HTTP servers — never live paid calls):**
   - Add `tests/test_<name>.py` covering success, `max_results`/`time_range` mapping, invalid upstream payloads, HTTP errors, and secret non-leakage.
   - Update `integrations/dsh/test/bridge.test.js`, `integrations/dsh/test/client.test.js`, and `integrations/dsh/test/provenance.test.js`.
8. **Documentation:**
   - Update `docs/providers.md` (provider details and common search controls table), `README.md`, `README.zh-CN.md`, `llms.txt`, and `llms-full.txt`.
