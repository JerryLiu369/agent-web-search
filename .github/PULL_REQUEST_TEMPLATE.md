## Summary

<!-- Describe what this PR changes and why. -->

## Related Issue / PR

<!-- Fixes #... -->

## Checklist

- [ ] Read [`AGENTS.md`](AGENTS.md) and [`ARCHITECTURE.md`](ARCHITECTURE.md); transport parity (stdio / HTTP / CLI) and env-only credentials are preserved
- [ ] `pytest -q` passes locally
- [ ] `ruff check .` and `ruff format --check .` pass locally
- [ ] `npm test` (DSH Node tests) passes locally
- [ ] If adding/updating a provider: updated `registry.py`, `.env.example`, `plugin.yaml`, `server.json`, `skills/agent-web-search/SKILL.md`, `integrations/dsh/`, `docs/providers.md`, and tests
- [ ] No secrets, `.env` files, or local machine paths included
