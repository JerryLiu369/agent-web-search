# Security Policy

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities, leaked credentials, or authentication bypasses.

Instead, report vulnerabilities privately through [GitHub Security Advisories](https://github.com/JerryLiu369/agent-web-search/security/advisories/new) on `JerryLiu369/agent-web-search`. Include:

- Affected component (CLI, MCP stdio/HTTP, Python API, Hermes plugin, or DSH bridge)
- Reproduction steps or a minimal proof of concept
- Impact assessment and suggested remediation, if known

## Credential & Deployment Security Practices

- **Environment-only secrets:** Store all provider API keys (`ARK_API_KEY`, `GEMINI_API_KEY`, `XAI_API_KEY`, `DEEPSEEK_API_KEY`, etc.) in environment variables on the host executing searches. Never pass keys in CLI arguments, MCP tool arguments, shell history, or committed files.
- **HTTP transport authentication:** Always set `AGENT_WEB_SEARCH_AUTH_TOKEN` to a cryptographically random token of at least 32 characters when running `agent-web-search-mcp --transport http` on any network-reachable host. Reserve `AGENT_WEB_SEARCH_ALLOW_ANONYMOUS=true` for isolated local or disposable demo environments.
- **Host & origin allowlists:** For public HTTP deployments behind a custom domain or reverse proxy, configure `AGENT_WEB_SEARCH_HTTP_ALLOWED_HOSTS` and `AGENT_WEB_SEARCH_HTTP_ALLOWED_ORIGINS`.
- **Outbound proxies:** Only route provider traffic through proxies you operate or trust (`HTTPS_PROXY`, `HTTP_PROXY`, `DDGS_PROXY`). Proxy operators can inspect destination hosts and traffic metadata.
- **Sanitized error outputs:** Upstream response bodies and credentials must never be echoed into `provider_errors`, CLI stderr, or DSH history logs.
