#!/usr/bin/env python3
"""Tika OpenAPI 调用脚本。

用法:
    export TIKA_SECRET="your_secret"
    python3 call_tika.py "你的问题"

或直接传入:
    TIKA_SECRET="xxx" python3 call_tika.py "你的问题"
"""

import sys
import json
import os
import urllib.request
import ssl

# ===== 配置（从环境变量读取，不要硬编码 secret） =====
SERVICE_ACCOUNT = "tikaapi_chenk_link"
TENANT_ID = os.environ.get("TIKA_TENANT_ID", "YOUR_TENANT_ID")
SECRET = os.environ["TIKA_SECRET"]  # 必须设置环境变量

# 办公网
JWT_AUTH_URL = "https://cloud-i18n.bytedance.net/auth/api/v1/jwt"
TIKA_BASE_URL = "https://tiksearch.tiktok-row.net/openapi/v1"

# uncomment 生产网:
# JWT_AUTH_URL = "https://cloud-i18n.byted.org/auth/api/v1/jwt"
# TIKA_BASE_URL = "https://tiksearch.byteintl.net/openapi/v1"


def get_jwt(secret: str) -> str:
    """获取 JWT token。"""
    req = urllib.request.Request(
        JWT_AUTH_URL,
        headers={"Authorization": f"Bearer {secret}"},
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
        return resp.headers["x-jwt-token"]


def api_call(jwt: str, method: str, path: str, body: dict | None = None) -> dict:
    """调用 Tika API（非流式）。"""
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(
        f"{TIKA_BASE_URL}{path}",
        data=data,
        method=method,
        headers={
            "X-Jwt-Token": jwt,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
        return json.loads(resp.read())


def stream_chat(jwt: str, tenant_id: str, conversation_id: str, query: str):
    """流式对话，逐行打印 SSE 事件。"""
    body = json.dumps({"query": query, "search_scope": ["knowledge", "lark_doc_search"]}).encode()
    req = urllib.request.Request(
        f"{TIKA_BASE_URL}/tenants/{tenant_id}/conversations/{conversation_id}/chats",
        data=body,
        method="POST",
        headers={
            "X-Jwt-Token": jwt,
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
        event_name = None
        for line in resp:
            line = line.decode("utf-8").strip()
            if line.startswith("event: "):
                event_name = line[7:]
            elif line.startswith("data: "):
                data_str = line[6:]
                data = json.loads(data_str)

                if event_name == "start":
                    print(f"[start] chat_id = {data['chat_id']}")
                elif event_name == "references":
                    print(f"\n{'='*50}")
                    print(f"[references] 检索到 {len(data['references'])} 个 chunk:")
                    for i, ref in enumerate(data["references"]):
                        content = ref.get("content", "")
                        print(f"  [{i+1}] title={ref.get('title')}")
                        print(f"       doc_id={ref.get('doc_id')}, seq_id_in_doc={ref.get('seq_id_in_doc')}")
                        print(f"       source={ref.get('source')}, doc_path={ref.get('doc_path')}")
                        print(f"       recall_score={ref.get('recall_score')}, refined_score={ref.get('refined_score')}")
                        print(f"       url={ref.get('url', 'N/A')}")
                        print(f"       content_length={len(content)} chars")
                        print(f"       content:\n{content}")
                    print(f"{'='*50}\n")
                elif event_name == "llm_thought":
                    print(f"[thought] {data['content']}", end="", flush=True)
                elif event_name == "llm_answer":
                    print(data["content"], end="", flush=True)
                elif event_name == "finish":
                    print(f"\n\n[finish] interrupted={data['interrupted']}")
                elif event_name == "error":
                    print(f"\n[ERROR] code={data['code']} message={data['message']}")


def main():
    secret = SECRET

    query = sys.argv[1] if len(sys.argv) > 1 else "给我讲一下nontt项目的poc业务联系人"

    print("=" * 50)
    print(f"Service Account: {SERVICE_ACCOUNT}")
    print(f"Tenant ID: {TENANT_ID}")
    print(f"Query: {query}")
    print("=" * 50)

    # Step 1: 获取 JWT
    print("\n>>> Step 1: 获取 JWT ...")
    jwt = get_jwt(secret)
    print(f"JWT obtained (length={len(jwt)})")

    # Step 2: 创建会话
    print("\n>>> Step 2: 创建会话 ...")
    conv = api_call(jwt, "POST", f"/tenants/{TENANT_ID}/conversations", {"conversation_name": query[:50]})
    conv_id = conv["data"]["conversation_id"]
    print(f"conversation_id = {conv_id}")

    # Step 3: 流式对话
    print(f"\n>>> Step 3: 流式对话 ...\n")
    stream_chat(jwt, str(TENANT_ID), str(conv_id), query)

    print("\nDone.")


if __name__ == "__main__":
    main()
