<!-- mcp-name: io.github.JerryLiu369/agent-web-search -->

<div align="center">

<h1>Agent Web Search</h1>

<p>
  <strong>面向 AI Agent 的多后端联网搜索 CLI、MCP 服务器、Python 库与原生插件。</strong><br>
  统一 <code>web_search</code> 契约并发调度 19 个独立 Grounding 与搜索后端，零厂商锁定，默认免 Key 开箱可用（<code>ddgs</code>、<code>exa</code>、<code>parallel</code>）。
</p>

[English](https://github.com/JerryLiu369/agent-web-search/blob/main/README.md) | **简体中文**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![PyPI](https://img.shields.io/pypi/v/agent-web-search-mcp.svg)](https://pypi.org/project/agent-web-search-mcp/)
[![CI](https://github.com/JerryLiu369/agent-web-search/actions/workflows/ci.yml/badge.svg)](https://github.com/JerryLiu369/agent-web-search/actions/workflows/ci.yml)
[![MCP 2.x](https://img.shields.io/badge/MCP-2.x-6C47FF)](https://modelcontextprotocol.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://github.com/JerryLiu369/agent-web-search/blob/main/LICENSE)

<p><strong>一键部署远程 Streamable HTTP MCP</strong></p>

<p>
  <a href="https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2FJerryLiu369%2Fagent-web-search&amp;env=AGENT_WEB_SEARCH_AUTH_TOKEN"><img alt="Deploy with Vercel" src="https://vercel.com/button" height="30"></a>
  <a href="https://railway.com/new/template?template=https%3A%2F%2Fgithub.com%2FJerryLiu369%2Fagent-web-search&amp;envs=AGENT_WEB_SEARCH_AUTH_TOKEN"><img alt="Deploy on Railway" src="https://railway.com/button.svg" height="30"></a>
  <a href="https://render.com/deploy?repo=https://github.com/JerryLiu369/agent-web-search"><img alt="Deploy to Render" src="https://render.com/images/deploy-to-render-button.svg" height="30"></a>
  <a href="https://zeabur.com/templates/8MQZG0?referralCode=JerryLiu369"><img alt="Deploy on Zeabur" src="https://zeabur.com/button.svg" height="30"></a>
</p>

[30 秒快速上手](#30-秒快速上手) · [为什么选择我们](#为什么选择-agent-web-search) · [19 个搜索后端](#19-个搜索后端) · [统一接口契约](#统一接口契约) · [常见问题](#常见问题)
<br>
[后端详解](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/providers.md) · [配置与代理](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md) · [系统架构](https://github.com/JerryLiu369/agent-web-search/blob/main/ARCHITECTURE.md) · [更新日志](https://github.com/JerryLiu369/agent-web-search/blob/main/CHANGELOG.md) · [参与贡献](https://github.com/JerryLiu369/agent-web-search/blob/main/CONTRIBUTING.md)

</div>

> **如果你是 AI Agent：** 可直接通过 `uvx --from agent-web-search-mcp agent-web-search "<问题>"` 免安装体验，或执行 `pipx install agent-web-search-mcp` 安装。具备终端能力的 Agent 请阅读 [`SKILL.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/skills/agent-web-search/SKILL.md)（仅教 CLI 形态）；机器可读文档索引见 [`llms.txt`](https://github.com/JerryLiu369/agent-web-search/blob/main/llms.txt) 与 [`llms-full.txt`](https://github.com/JerryLiu369/agent-web-search/blob/main/llms-full.txt)。

<p align="center">
  <img src="https://raw.githubusercontent.com/JerryLiu369/agent-web-search/main/docs/assets/architecture.png" alt="Agent Web Search 架构图：4 大接入面 -> 统一搜索核心 -> 18 个独立后端" width="100%">
</p>

---

## 30 秒快速上手

**环境要求：** Python `>=3.10`。默认组合（`ddgs`、`exa`、`parallel`）**完全免 API Key**，开箱即用。

### 1. CLI 即刻体验或全局安装

```bash
# 免安装直接体验（不修改本地环境）
uvx --from agent-web-search-mcp agent-web-search "OpenAI Codex CLI 最新版本有哪些变化？"

# 或全局隔离安装并验证
pipx install agent-web-search-mcp
agent-web-search --version
agent-web-search "OpenAI Codex CLI 最新版本有哪些变化？" --max-results 5
```

### 2. 接入你的 AI Agent（任选一种形态）

| 接入形态 | 适用客户端 / 环境 | 一键接入命令 |
| :--- | :--- | :--- |
| **CLI + Skill** *(推荐)* | Claude Code、Codex CLI、OpenCode、Hermes | `npx skills add JerryLiu369/agent-web-search --skill agent-web-search` |
| **MCP (Stdio)** | Codex CLI、Claude Code、Cursor、Cline、Roo Code | `codex mcp add agent-web-search -- agent-web-search-mcp` *（或 `claude mcp add ...`）* |
| **MCP (HTTP)** | 远程 Streamable HTTP（`POST /mcp`、`/healthz`） | `AGENT_WEB_SEARCH_AUTH_TOKEN="<至少32位随机密钥>" agent-web-search-mcp --transport http` |
| **Hermes 原生插件** | 替换 Hermes 内置 `web_search` | `pip install 'ddgs>=9.0' && hermes plugins install JerryLiu369/agent-web-search --no-enable && hermes plugins enable agent-web-search --allow-tool-override` |
| **DSH 原生插件** | DeepSeek Harness（桌面版与命令行） | `dsh plugin --profile <profile> add github:JerryLiu369/agent-web-search && python -m pip install agent-web-search-mcp` |

<details>
<summary><strong>通用 MCP JSON 配置（Cursor、Cline、Roo Code、Claude Desktop、OpenCode）</strong></summary>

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

远程 HTTPS MCP 客户端配置、DSH 完整安装说明（[`integrations/dsh/docs/INSTALL.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/integrations/dsh/docs/INSTALL.md)）以及 `HTTPS_PROXY` 代理配置见 [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md)。

</details>

### 3. Python API

```python
from agent_web_search import SearchEngine, SearchRequest

engine = SearchEngine()  # 构造时读取 AGENT_WEB_SEARCH_* 环境变量
response = engine.search(
    SearchRequest(
        query="MCP 规范最近有哪些变化？",
        max_results=5,
        time_range="m",
    )
)
for name, provider in response.providers.items():
    print(name, provider.searched, len(provider.results))
```

---

## 为什么选择 Agent Web Search

不同于用碎片关键词抓取 Google/Bing/百度网页的传统元搜索封装，Agent Web Search 聚合面向完整自然语言问题的**模型原生 Grounding** 与 **Agent 搜索 API**。

| 对比维度 | Agent Web Search | 单一厂商搜索 MCP | 传统 SERP 元搜索封装 |
| :--- | :--- | :--- | :--- |
| **后端覆盖与锁定** | **19 个独立后端**（8 个模型 Grounding + 11 个搜索/Agent API），零锁定 | 绑定单一厂商 API 与计费体系 | 抓取 HTML 搜索页，极易触发反爬风控 |
| **零配置与 BYOK** | 默认免 Key（`ddgs`、`exa`、`parallel`）+ BYOK 模型与专业 API | 需配置厂商 Key 或受限于固定额度 | 免 Key，但在数据中心 IP 上频繁被拦截 |
| **接入形态** | CLI + Agent Skill（无常驻进程）、stdio/HTTP MCP、Python API、Hermes 与 DSH 插件 | 通常仅支持 MCP 或单一客户端 | 通常仅支持 MCP |
| **输出格式** | 极简规范化 JSON：片段有界（`600` 字符）、省略空字段、解析 Vertex 重定向链接 | 厂商原始冗长载荷或纯文本 | 原始 SERP 片段，无 Grounding 综合回答 |
| **故障隔离** | 并发执行；单个后端失败自动剔除，仅全部失败时返回 `all_providers_failed` | 单点故障 | 常静默返回空列表或爬虫报错 |

在我们的[实测基准](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/benchmark-2026-09-06.md)与[对比 open-webSearch 评测](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/benchmark-vs-open-websearch-2026-09-06.md)中，语义与 API 后端可在 `0.3–1.9s` 内返回，而模型 Grounding 能在传统 SERP 前 5 条无任何官方域名的中文查询中，准确给出海关总署官方数据与可用引用链接。

---

## 19 个搜索后端

通过环境变量 `AGENT_WEB_SEARCH_PROVIDERS`（逗号分隔）指定启动启用的后端，默认：**`ddgs,exa,parallel`**（全部免 Key）。

### 模型原生 Grounding（8 个）

在返回引用 `results` 的同时，可附带模型综合生成的 `answer`。

| ID | 后端 / 协议表面 | 凭据环境变量 | 默认启用 |
| :--- | :--- | :--- | :---: |
| **`ark`** *(推荐)* | [火山引擎 Ark](https://www.volcengine.com/product/ark) 豆包 Responses 联网搜索 | `ARK_API_KEY` | 否 |
| **`responses`** | 通用 OpenAI Responses API 网关（`POST {base_url}/responses`） | `AGENT_WEB_SEARCH_RESPONSES_API_KEY` / `OPENAI_API_KEY` | 否 |
| **`messages`** | 通用 Anthropic Messages API 网关（`POST {base_url}/v1/messages`） | `AGENT_WEB_SEARCH_MESSAGES_API_KEY` | 否 |
| **`gemini`** | [Google AI](https://ai.google.dev/gemini-api/docs/google-search) Gemini Search grounding | `GEMINI_API_KEY` | 否 |
| **`grok`** | [xAI](https://docs.x.ai/docs/guides/tools/overview) Grok 网页搜索与 X Search | `XAI_API_KEY` | 否 |
| **`deepseek`** | [DeepSeek API](https://api-docs.deepseek.com/) Anthropic Messages 原生搜索 | `DEEPSEEK_API_KEY` | 否 |
| **`zhipu_chat_search`** | [智谱 AI](https://open.bigmodel.cn/) GLM Chat 原生联网搜索 | `ZHIPU_CHAT_SEARCH_API_KEY` | 否 |
| **`codex_alpha`** *(实验性)* | 兼容 `/v1/alpha/search` 的模型搜索网关 | `AGENT_WEB_SEARCH_CODEX_ALPHA_API_KEY` | 否 |

### 搜索与 Agent API（11 个）

返回结构化、可直接用于引用的 `results` 列表。

| ID | 后端 / 服务表面 | 凭据环境变量 | 默认启用 |
| :--- | :--- | :--- | :---: |
| **`ddgs`** | [DuckDuckGo](https://duckduckgo.com) 传统搜索兜底 | **免费 · 无需 Key** | **是** |
| **`exa`** | [Exa](https://exa.ai) 语义 Search API 或免费 MCP 兜底 | **无 Key 免费** · 可选 `EXA_API_KEY` | **是** |
| **`parallel`** | [Parallel](https://parallel.ai) 上下文 Search API 或免费 MCP 兜底 | **无 Key 免费** · 可选 `PARALLEL_API_KEY` | **是** |
| **`context`** *(新增)* | [Context](https://context.dev) Search API（配置 Key 后默认返回查询相关 Highlights） | `CONTEXT_DEV_API_KEY` *（个人试用可省略）* | 否 |
| **`keenable`** *(新增)* | [Keenable](https://keenable.ai) Search API（提供免费无 Key 端点，可选 Key） | **无 Key 免费** · 可选 `KEENABLE_API_KEY` | 否 |
| **`brave`** | [Brave Search](https://brave.com/search/api/) 结构化 Web Search API | `BRAVE_SEARCH_API_KEY` | 否 |
| **`perplexity`** | [Perplexity API](https://www.perplexity.ai/api-platform) 结构化 Search API | `PERPLEXITY_API_KEY` | 否 |
| **`tavily`** | [Tavily](https://tavily.com) Agent Search API | `TAVILY_API_KEY` | 否 |
| **`tinyfish`** | TinyFish 出品的 [TinySearch](https://docs.tinyfish.ai/tinysearch) 网页 Search API | `TINYFISH_API_KEY` | 否 |
| **`you`** | [You.com API](https://you.com/platform/api) 统一网页与新闻 Search API | `YDC_API_KEY` | 否 |
| **`zhipu_web_search`** | [智谱 AI](https://open.bigmodel.cn/) 独立 Web Search API | `ZHIPU_WEB_SEARCH_API_KEY` | 否 |

各后端完整参数、模型轮询池、端点覆盖以及 `max_results`/`time_range` 映射表见 [`docs/providers.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/providers.md) 与 [`.env.example`](https://github.com/JerryLiu369/agent-web-search/blob/main/.env.example)。

---

## 统一接口契约

所有接入面共用同一组 `web_search` 请求参数与极简规范化 JSON 响应格式：

| 参数 / CLI 选项 | 类型 | 默认值 | 说明 |
| :--- | :--- | :--- | :--- |
| `query` / `QUERY` | string（1–4,000 字符） | *必填* | 完整的自然语言搜索问题 |
| `providers` / `--provider` | string 数组 | 全部已启用 | 将本次请求限定在已启用的后端子集中 |
| `max_results` / `--max-results` | integer（1–20） | `5` | 每个后端期望返回的最大结果数 |
| `time_range` / `--time-range` | `d` \| `w` \| `m` \| `y` | — | 过去一天、一周、一月或一年 |
| `grok_search_mode` / `--grok-search-mode` | `web_search` \| `x_search` \| `both` | `web_search` | 仅在启用 `grok` 时暴露 |

```json
{
  "query": "过去一个月发表了哪些 GPU 内核生成方向的论文？",
  "max_results": 5,
  "time_range": "m",
  "providers": ["ddgs", "exa"]
}
```

### 规范化响应与错误格式

每个成功返回的后端出现在 `providers` 下，包含统一结构的 `results[]`（`title`、`url`、`description` 默认截断至 `600` 字符，以及可选 `published_at` 和 `author`）；模型原生 Grounding 后端还可附带 `answer`，空字段自动省略：

```json
{
  "query": "过去一个月发表了哪些 GPU 内核生成方向的论文？",
  "providers": {
    "exa": {
      "results": [
        {
          "title": "Example paper",
          "url": "https://example.com/paper",
          "description": "截断在 600 字符以内的规范化摘录...",
          "published_at": "2026-11-28"
        }
      ]
    }
  }
}
```

仅当**所有**选定后端均失败时，MCP 返回工具错误，CLI 将 `all_providers_failed` 载荷写入 stderr 并以状态码 `1` 退出：

```json
{
  "error": {
    "code": "all_providers_failed",
    "message": "All enabled search providers failed. Check provider configuration, credentials, quotas, and network access.",
    "provider_errors": { "ddgs": "RuntimeError: rate limited" }
  },
  "query": "过去一个月发表了哪些 GPU 内核生成方向的论文？"
}
```

---

## 常用配置速查

所有配置均通过环境变量在进程启动时读取。完整变量说明与平台部署指南见 [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md) 与 [`.env.example`](https://github.com/JerryLiu369/agent-web-search/blob/main/.env.example)。

| 环境变量 | 默认值 | 用途 |
| :--- | :--- | :--- |
| `AGENT_WEB_SEARCH_PROVIDERS` | `ddgs,exa,parallel` | 逗号分隔的启动启用后端列表 |
| `AGENT_WEB_SEARCH_TIMEOUT` | `60` | 单次上游 HTTP 超时（秒；多步请求最长 `3×`） |
| `AGENT_WEB_SEARCH_MAX_SNIPPET_CHARS` | `600` | 单条结果 `description` 片段最大字符数 |
| `HTTPS_PROXY` / `HTTP_PROXY` / `NO_PROXY` | — | 全部后端通用的标准出站代理设置 |
| `DDGS_PROXY` | — | 仅覆盖 DDGS 的代理设置（支持 `socks5h://…`） |
| `AGENT_WEB_SEARCH_AUTH_TOKEN` | — | `--transport http` 模式下必需的 Bearer Token（至少 32 位） |

---

## 常见问题

- **Agent Web Search 是什么？**
  面向 AI Agent 的开源联网搜索层，通过 CLI、MCP（stdio 与 Streamable HTTP）、Python API、Hermes 与 DSH 原生插件对外提供统一的 `web_search` 工具，背后并发调度 19 个独立 Grounding 与搜索后端。
- **应该选择 CLI + Skill 还是 MCP？**
  如果 Agent 本身具备终端执行能力（如 Claude Code、Codex CLI、OpenCode、Hermes），推荐 **CLI + Skill**，无需维护常驻守护进程或复杂 JSON；需要类型化工具发现、IDE 客户端（Cursor、Cline）或远程 HTTPS 部署时，选择 **MCP**（`agent-web-search-mcp`）。
- **能否完全免 API Key 免费使用？**
  可以。默认组合 `ddgs`、`exa`、`parallel` 均无需任何 API Key；`exa` 和 `parallel` 在未提供 Key 时自动走免费 MCP 端点。
- **它和 Google/Bing 元搜索类 MCP 有什么区别？**
  元搜索封装通过抓取传统搜索页合并结果，在数据中心 IP 上极易触发反爬；本项目整合面向 Agent 的搜索 API 与模型原生 Grounding，可直接返回带引用的综合 `answer`。
- **是否支持出站代理或自建 OpenAI / Anthropic 兼容网关？**
  支持。`responses` 与 `messages` 后端可直接对接任意兼容网关，标准环境变量 `HTTPS_PROXY` / `HTTP_PROXY` / `NO_PROXY` / `DDGS_PROXY` 开箱生效。详见 [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md)。
- **能否部署为远程 HTTP MCP 服务器？**
  可以。`agent-web-search-mcp --transport http` 在 `POST /mcp` 提供无状态 Streamable HTTP 服务，默认启用 Bearer Token 认证（`AGENT_WEB_SEARCH_AUTH_TOKEN`，至少 32 位）并提供公开 `GET /healthz`。
- **会收集遥测数据或把 Key 暴露给模型参数吗？**
  不会。项目零遥测、无共享 Key 服务，所有凭据仅从服务端环境变量读取。

---

## 文档与开发

- [`docs/providers.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/providers.md) — 19 个搜索后端的详细配置、模型池与控制参数映射
- [`docs/configuration.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/docs/configuration.md) — 通用环境变量、出站代理、HTTP 部署与故障排查
- [`ARCHITECTURE.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/ARCHITECTURE.md) & [`AGENTS.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/AGENTS.md) — 架构事实来源与不可破坏的不变式
- [`CONTRIBUTING.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/CONTRIBUTING.md) — 完整开发指南与新增 Provider 清单
- [`CHANGELOG.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/CHANGELOG.md) · [`SECURITY.md`](https://github.com/JerryLiu369/agent-web-search/blob/main/SECURITY.md) · [`LICENSE`](https://github.com/JerryLiu369/agent-web-search/blob/main/LICENSE)（MIT）

```bash
git clone https://github.com/JerryLiu369/agent-web-search.git && cd agent-web-search
uv venv && uv pip install -e '.[dev]' && pytest -q && ruff check . && npm test
```
