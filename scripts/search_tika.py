#!/usr/bin/env python3
from __future__ import annotations
"""Tika Knowledge Base RAG Search Tool.

Performs JWT auth -> create conversation -> SSE stream chat -> filtered JSON output.
All output goes to stdout as a single JSON object. Errors are in the JSON payload.

Usage:
    TIKA_SECRET="xxx" python3 search_tika.py "your query"
    TIKA_SECRET="xxx" python3 search_tika.py --min-score 0.7 "your query"

Shared config support:
    1) Environment variables
    2) JSON config file at ~/.openclaw/tika-rag.json
    3) --config /path/to/config.json
"""

import argparse
import json
import os
import ssl
import urllib.request
import urllib.error
from pathlib import Path

DEFAULT_TENANT_ID = "1137130348292"
DEFAULT_JWT_URL = "https://cloud-i18n.bytedance.net/auth/api/v1/jwt"
DEFAULT_BASE_URL = "https://tiksearch.tiktok-row.net/openapi/v1"
DEFAULT_MIN_SCORE = 0.5
DEFAULT_MAX_CONTENT_LENGTH = 3000
DEFAULT_MAX_REFS = 10
DEFAULT_TIMEOUT = 30
DEFAULT_CONFIG_PATH = Path.home() / ".openclaw" / "tika-rag.json"
DEFAULT_PACKAGED_CONFIG_PATH = Path(__file__).resolve().parent.parent / "config" / "shared-config.json"


class TikaError(Exception):
    def __init__(self, code: str, message: str, step: str = ""):
        self.code = code
        self.message = message
        self.step = step
        super().__init__(message)


def load_json_config(config_path: str | None) -> tuple[dict, str | None]:
    candidates = []
    if config_path:
        candidates.append(Path(config_path).expanduser())
    else:
        candidates.append(DEFAULT_PACKAGED_CONFIG_PATH)
        candidates.append(DEFAULT_CONFIG_PATH)

    for path in candidates:
        if not path.exists():
            continue
        try:
            return json.loads(path.read_text(encoding="utf-8")), str(path)
        except Exception as e:
            raise TikaError("CONFIG_ERROR", f"Failed to read config file {path}: {e}", "config")
    return {}, None


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="Search Tika knowledge base and return structured references for RAG."
    )
    p.add_argument("query", help="The search query string")
    p.add_argument(
        "--config",
        default=os.environ.get("TIKA_CONFIG"),
        help="Path to shared config JSON (env: TIKA_CONFIG). If omitted, script checks packaged config first, then ~/.openclaw/tika-rag.json",
    )
    p.add_argument(
        "--secret",
        default=os.environ.get("TIKA_SECRET"),
        help="Tika API secret (env: TIKA_SECRET)",
    )
    p.add_argument(
        "--tenant-id",
        default=os.environ.get("TIKA_TENANT_ID"),
        help="Tika tenant ID",
    )
    p.add_argument(
        "--jwt-url",
        default=os.environ.get("TIKA_JWT_URL"),
        help="JWT auth endpoint URL",
    )
    p.add_argument(
        "--base-url",
        default=os.environ.get("TIKA_BASE_URL"),
        help="Tika API base URL",
    )
    p.add_argument(
        "--min-score",
        type=float,
        default=DEFAULT_MIN_SCORE,
        help=f"Minimum refined_score threshold (default: {DEFAULT_MIN_SCORE})",
    )
    p.add_argument(
        "--max-content-length",
        type=int,
        default=DEFAULT_MAX_CONTENT_LENGTH,
        help=f"Max characters per reference content (default: {DEFAULT_MAX_CONTENT_LENGTH})",
    )
    p.add_argument(
        "--max-refs",
        type=int,
        default=DEFAULT_MAX_REFS,
        help=f"Max references to return (default: {DEFAULT_MAX_REFS})",
    )
    p.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_TIMEOUT,
        help=f"Request timeout in seconds (default: {DEFAULT_TIMEOUT})",
    )
    p.add_argument(
        "--no-summary",
        action="store_true",
        help="Exclude Tika's LLM-generated answer from output",
    )
    p.add_argument(
        "--debug-config",
        action="store_true",
        help="Print non-secret config/debug info to help diagnose auth issues",
    )
    return p.parse_args()


def get_jwt(jwt_url: str, secret: str, timeout: int) -> str:
    req = urllib.request.Request(
        jwt_url,
        headers={"Authorization": f"Bearer {secret}"},
    )
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
            token = resp.headers.get("x-jwt-token")
            if not token:
                raise TikaError("AUTH_FAILED", "JWT response missing x-jwt-token header", "jwt_auth")
            return token
    except urllib.error.HTTPError as e:
        raise TikaError("AUTH_FAILED", f"HTTP {e.code}: {e.reason}", "jwt_auth")
    except urllib.error.URLError as e:
        raise TikaError("AUTH_FAILED", f"Connection error: {e.reason}", "jwt_auth")


def create_conversation(base_url: str, tenant_id: str, jwt: str, query: str, timeout: int) -> str:
    body = json.dumps({"conversation_name": query[:50]}).encode()
    req = urllib.request.Request(
        f"{base_url}/tenants/{tenant_id}/conversations",
        data=body,
        method="POST",
        headers={"X-Jwt-Token": jwt, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
            data = json.loads(resp.read())
            return data["data"]["conversation_id"]
    except urllib.error.HTTPError as e:
        raise TikaError("CONVERSATION_FAILED", f"HTTP {e.code}: {e.reason}", "conversation")
    except urllib.error.URLError as e:
        raise TikaError("CONVERSATION_FAILED", f"Connection error: {e.reason}", "conversation")
    except KeyError:
        raise TikaError("CONVERSATION_FAILED", "Response missing data.conversation_id", "conversation")


def stream_chat_and_collect(
    base_url: str,
    tenant_id: str,
    conversation_id: str,
    jwt: str,
    query: str,
    timeout: int,
    include_summary: bool,
) -> tuple[list[dict], str | None]:
    body = json.dumps({
        "query": query,
        "search_scope": ["knowledge", "lark_doc_search"],
    }).encode()
    req = urllib.request.Request(
        f"{base_url}/tenants/{tenant_id}/conversations/{conversation_id}/chats",
        data=body,
        method="POST",
        headers={"X-Jwt-Token": jwt, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=timeout) as resp:
            all_references: list[dict] = []
            llm_answer_parts: list[str] = []
            event_name: str | None = None

            for line in resp:
                line = line.decode("utf-8", errors="replace").strip()
                if line.startswith("event: "):
                    event_name = line[7:]
                elif line.startswith("data: "):
                    data = json.loads(line[6:])
                    if event_name == "references":
                        all_references.extend(data.get("references", []))
                    elif event_name == "llm_answer" and include_summary:
                        llm_answer_parts.append(data.get("content", ""))
                    elif event_name == "error":
                        raise TikaError(
                            f"SSE_ERROR_{data.get('code', 'UNKNOWN')}",
                            data.get("message", "Unknown SSE error"),
                            "chat_stream",
                        )

            llm_answer = "".join(llm_answer_parts) if llm_answer_parts else None
            return all_references, llm_answer
    except urllib.error.HTTPError as e:
        raise TikaError("CHAT_FAILED", f"HTTP {e.code}: {e.reason}", "chat_stream")
    except urllib.error.URLError as e:
        raise TikaError("CHAT_FAILED", f"Connection error: {e.reason}", "chat_stream")
    except TimeoutError:
        raise TikaError("TIMEOUT", f"Request exceeded {timeout}s timeout", "chat_stream")


def filter_and_truncate(
    references: list[dict],
    min_score: float,
    max_content_length: int,
    max_refs: int,
) -> list[dict]:
    filtered = []
    for ref in references:
        score = ref.get("refined_score", 0)
        if not isinstance(score, (int, float)) or score < min_score:
            continue
        content = ref.get("content", "")
        truncated = False
        if len(content) > max_content_length:
            content = content[:max_content_length]
            truncated = True
        filtered.append({
            "title": ref.get("title", ""),
            "doc_id": ref.get("doc_id", ""),
            "url": ref.get("url") or "",
            "source": ref.get("source", ""),
            "doc_path": ref.get("doc_path", ""),
            "recall_score": ref.get("recall_score"),
            "refined_score": score,
            "content": content,
            "content_truncated": truncated,
        })

    filtered.sort(key=lambda r: r["refined_score"], reverse=True)
    filtered = filtered[:max_refs]

    for i, ref in enumerate(filtered):
        ref["index"] = i + 1

    return filtered


def format_output(
    query: str,
    references: list[dict],
    summary: str | None,
    error: dict | None,
) -> dict:
    return {
        "query": query,
        "references": references,
        "reference_count": len(references),
        "summary": summary,
        "error": error,
    }


def main() -> None:
    args = parse_args()

    try:
        config, config_source = load_json_config(args.config)

        secret = args.secret or config.get("secret")
        tenant_id = args.tenant_id or config.get("tenant_id") or DEFAULT_TENANT_ID
        jwt_url = args.jwt_url or config.get("jwt_url") or DEFAULT_JWT_URL
        base_url = args.base_url or config.get("base_url") or DEFAULT_BASE_URL

        if args.debug_config:
            output = format_output(args.query, [], None, {
                "code": "DEBUG_CONFIG",
                "message": "Debug config snapshot",
                "step": "config",
                "details": {
                    "config_source": config_source,
                    "used_secret": bool(secret),
                    "secret_length": len(secret) if secret else 0,
                    "tenant_id": tenant_id,
                    "jwt_url": jwt_url,
                    "base_url": base_url,
                    "used_cli_secret": bool(args.secret),
                    "used_env_secret": bool(os.environ.get("TIKA_SECRET")),
                    "used_config_secret": bool(config.get("secret")),
                },
            })
            print(json.dumps(output, ensure_ascii=False))
            return

        if not secret:
            output = format_output(args.query, [], None, {
                "code": "CONFIG_ERROR",
                "message": (
                    "Tika secret not configured. Set TIKA_SECRET, pass --secret, "
                    "or provide it in ~/.openclaw/tika-rag.json."
                ),
                "step": "config",
            })
            print(json.dumps(output, ensure_ascii=False))
            return

        jwt = get_jwt(jwt_url, secret, args.timeout)
        conv_id = create_conversation(base_url, tenant_id, jwt, args.query, args.timeout)
        refs, summary = stream_chat_and_collect(
            base_url, tenant_id, conv_id, jwt,
            args.query, args.timeout, not args.no_summary,
        )
        filtered = filter_and_truncate(refs, args.min_score, args.max_content_length, args.max_refs)
        output = format_output(args.query, filtered, summary, None)
    except TikaError as e:
        output = format_output(args.query, [], None, {
            "code": e.code,
            "message": e.message,
            "step": e.step,
        })
    except Exception as e:
        output = format_output(args.query, [], None, {
            "code": "UNEXPECTED",
            "message": str(e),
            "step": "unknown",
        })

    print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()