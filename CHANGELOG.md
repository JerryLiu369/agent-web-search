# Changelog

All notable changes to **Agent Web Search** are documented in this file. Entries are derived from the repository's release history and commit log.

## [0.9.0] - 2026-12-10

### Added
- Optional `context` search provider (`CONTEXT_DEV_API_KEY`) supporting query-relevant Highlights when keyed, personal keyless trials, native `numResults` and `freshness` mapping, and full DeepSeek Harness (DSH) integration ([#16](https://github.com/JerryLiu369/agent-web-search/pull/16)).
- Visual architecture diagram (`docs/assets/architecture.png`) and split reference docs (`docs/providers.md`, `docs/configuration.md`).
- Community and governance documentation: `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, and `.github/` issue/PR templates.

### Changed
- Streamlined bilingual `README.md` and `README.zh-CN.md` while preserving all provider, configuration, and deployment details in `docs/`.
- Synchronized all manifests, Python/DSH versions, `llms.txt`, and `llms-full.txt` to `0.9.0` and the 17-provider lineup.
- Archived historical `IMPLEMENTATION_REPORT.md` to `docs/archive/IMPLEMENTATION_REPORT.md`.

## [0.8.3] - 2026-12-01

### Added
- `llms-full.txt` single-file machine-readable documentation reference, positioning comparison table, and expanded FAQ.

### Fixed
- Resolved Vertex AI grounding redirect URLs (`vertexaisearch.cloud.google.com/grounding-api-redirect/...`) in `responses` results to their target URLs.
- Normalized and bounded result `description` snippets via `AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS` (default `600`) at sentence/word boundaries.
- Omitted empty fields from normalized JSON search output.

## [0.8.2] - 2026-11-13

### Added
- `AGENT_WEB_SEARCH_RESPONSES_REASONING_EFFORT` option for generic OpenAI Responses API grounding requests.

### Changed
- Documented standard outbound proxy environment variables (`HTTPS_PROXY`, `HTTP_PROXY`, `NO_PROXY`, `DDGS_PROXY`) ([#12](https://github.com/JerryLiu369/agent-web-search/pull/12)).
- Declared DSH `0.2.2-rc.1` compatibility in `integrations/dsh/package.json`.

## [0.8.1] - 2026-10-23

### Fixed
- Validated Parallel MCP responses before continuing search ([#10](https://github.com/JerryLiu369/agent-web-search/pull/10)).

### Changed
- Improved Quickstart & Installation flow, mobile-friendly ASCII diagrams, and agent-pointer blocks to `SKILL.md` and `llms.txt`.

## [0.8.0] - 2026-10-01

### Added
- Native DeepSeek Harness (DSH) plugin (`integrations/dsh/`) bridged to `agent-web-search-mcp` over stdio, including citation-card rendering and agent-scope installation ([#8](https://github.com/JerryLiu369/agent-web-search/pull/8)).
- `screenshots.json` showcase metadata for DSH market listings.

### Changed
- Adjusted default `max_results` from `10` to `5` (keeping the `1–20` range).
- Relaxed `mcp` dependency floor to `>=2.0,<3` for compatibility with Hermes Agent (`mcp==2.0.0`).

## [0.7.5] - 2026-09-06

### Added
- Generic OpenAI `responses` and Anthropic `messages` model-native web search grounding providers ([#6](https://github.com/JerryLiu369/agent-web-search/pull/6)).
- MCP Registry `server.json`, PyPI `mcp-name` ownership marker, and automated MCP Registry publishing workflow ([#2](https://github.com/JerryLiu369/agent-web-search/pull/2), [#3](https://github.com/JerryLiu369/agent-web-search/pull/3), [#4](https://github.com/JerryLiu369/agent-web-search/pull/4)).
- Measured benchmarks comparing agent-native grounding vs. traditional SERP scraping (`docs/benchmark-2026-09-06.md`, `docs/benchmark-vs-open-websearch-2026-09-06.md`).

### Fixed
- Resolved `time_range` (`d`/`w`/`m`/`y`) to concrete dates in model-backed search prompts.
- Eliminated plugin security scanner false positives and expanded provider error sanitization tests.
