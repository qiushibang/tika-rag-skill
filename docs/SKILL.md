---
name: tika-rag
description: >-
  Search the Tika internal knowledge base and return relevant document chunks
  for retrieval-augmented generation. Use this skill whenever you need to
  answer questions that require internal company knowledge — project details,
  POC business contacts, technical documentation, policy documents, meeting
  notes, or anything stored in Lark docs and the Tika knowledge base. Trigger
  this even if the user does not explicitly ask to "search Tika"; any question
  about internal projects, contacts, or documentation should go through Tika first.
  Supports knowledge base search and Lark document search simultaneously.
---

# Tika RAG

Search Tika's internal knowledge base via API and return structured retrieval
results. Tika searches across both the managed knowledge base and Lark
documents, so it covers project documentation, meeting notes, policy files, and
more.

## How it works

The search script handles the full API pipeline automatically:
JWT authentication → conversation creation → SSE streaming chat →
filtering and formatting.

The script is a standalone Python tool that uses only the standard library.
It outputs a single JSON object to stdout.

## 配置说明

本 skill 支持“打包即用”的共享配置分发方式。
如果安装包中已经包含 `config/shared-config.json`，同部门同事安装后**无需额外创建配置文件**，即可直接使用。

配置优先级如下：
1. 命令行参数（`--secret`、`--tenant-id`、`--jwt-url`、`--base-url`）
2. 环境变量（`TIKA_SECRET`、`TIKA_TENANT_ID`、`TIKA_JWT_URL`、`TIKA_BASE_URL`）
3. skill 包内配置文件（`config/shared-config.json`）
4. 本地兜底配置文件（`~/.openclaw/tika-rag.json`，可选；也可通过 `TIKA_CONFIG` 或 `--config` 覆盖）

运行前提：
- 本机需要可用的 `python3`
- 建议处于办公网环境，或已连接 VPN
- 若分发包已内置共享配置，通常无需用户再手动修改配置

包内配置示例：

```json
{
  "secret": "your-shared-secret",
  "tenant_id": "1137130348292",
  "jwt_url": "https://cloud-i18n.bytedance.net/auth/api/v1/jwt",
  "base_url": "https://tiksearch.tiktok-row.net/openapi/v1"
}
```

## 使用方式

### 作为 agent skill 自动使用
在正常的 agent 使用场景中，用户**不需要手动运行脚本**。
当 agent 处理内部知识类问题（如项目资料、POC 联系人、技术文档、政策说明、会议纪要等）时，应自动触发本 skill 进行检索。

### 命令行手动调试
```bash
python3 ~/.agents/skills/tika-rag/scripts/search_tika.py "你的查询问题"
```

如果是面向团队分发的安装包，推荐将 `config/shared-config.json` 一并打包在 skill 内，这样同事安装后即可直接使用。

### Options

| Flag | Default | Why you might change it |
|------|---------|------------------------|
| `--min-score` | 0.5 | Lower to 0.3 for broader results; raise to 0.7 for high precision |
| `--max-content-length` | 3000 | Reduce to 1500 if context window is tight |
| `--max-refs` | 10 | Fewer refs = less context usage but may miss relevant info |
| `--timeout` | 30 | Increase for complex queries that need more retrieval time |
| `--no-summary` | off | Use when you only want raw chunks, not Tika's own answer |

## Output format

A single JSON object on stdout:

```json
{
  "query": "the search query",
  "references": [
    {
      "index": 1,
      "title": "Document Title",
      "doc_id": "abc123",
      "url": "https://...",
      "source": "knowledge",
      "doc_path": "/path/to/doc",
      "recall_score": 0.98,
      "refined_score": 0.85,
      "content": "The retrieved chunk text...",
      "content_truncated": false
    }
  ],
  "reference_count": 5,
  "summary": "Tika's LLM-generated answer based on the references",
  "error": null
}
```

### Field meanings

- `recall_score` — Initial retrieval score (embedding vector similarity). Can
  exceed 1.0 for dot-product based similarity. Higher is more relevant.
- `refined_score` — Post-reranking relevance score. Normalized 0–1 range.
  This is the more reliable signal; filtering and sorting use this field.
- `content_truncated` — When true, the chunk was longer than
  `--max-content-length` and was cut off. Consider fetching the original
  document via `url` for the full text.
- `summary` — The answer Tika's own LLM produced from the retrieved chunks.
  Useful as a supplementary reference, but the raw `references` are more
  authoritative when details conflict.

## How to use the results

1. **Run the script** with the user's query. If the query is vague, try to
   extract the core question first.
2. **Parse stdout as JSON.**
3. **Check `error` first.** If non-null, the search failed. Report the error
   to the user — do not pretend to have knowledge you do not have.
4. **Read `summary` as orientation.** It gives you a quick overview of what
   Tika found. This helps you understand the topic before diving into chunks.
5. **Use `references` as your primary grounding.** These are the actual
   retrieved document chunks. Cite them when answering — include `title` and
   `url` so the user can verify.
6. **Synthesize, do not copy-paste.** Combine information across references
   into a coherent answer. If references disagree, note the conflict and
   prioritize the higher-scored chunk.
7. **If results are poor**, try re-running with different parameters: broader
   query, lower `--min-score`, or different phrasing.

## Error handling

Errors are returned in the JSON `error` field, not via exit codes. Always check
this field before using references.

| Code | What happened | What to do |
|------|-------------|------------|
| `AUTH_FAILED` | JWT auth failed | Check network; may need VPN |
| `CONVERSATION_FAILED` | Cannot create conversation | Retry; may be transient |
| `CHAT_FAILED` | SSE stream request failed | Retry with a simpler query |
| `TIMEOUT` | Request exceeded `--timeout` | Increase timeout and retry |
| `UNEXPECTED` | Unknown error | Report the raw message to user |

## Example session

User asks: "nontt 项目的 POC 业务联系人是谁？"

You run:
```bash
python3 ~/.agents/skills/tika-rag/scripts/search_tika.py "nontt项目 POC 业务联系人"
```

You get back references with titles, URLs, and content about the nontt project.
The summary gives an overview. You then synthesize the references into a clear
answer, citing specific documents with their URLs.