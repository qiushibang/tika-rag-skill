#!/usr/bin/env python3
"""Tika OpenAPI 原始输出打印 — 不做任何解析，直接打印 API SSE 流。

用法:
    python3 call_tika_raw.py "你的问题"
"""

import sys
import json
import os
import urllib.request
import ssl

SERVICE_ACCOUNT = "tikaapi_chenk_link"
TENANT_ID = os.environ.get("TIKA_TENANT_ID", "YOUR_TENANT_ID")
SECRET = os.environ["TIKA_SECRET"]  # 必须设置环境变量

JWT_AUTH_URL = "https://cloud-i18n.bytedance.net/auth/api/v1/jwt"
TIKA_BASE_URL = "https://tiksearch.tiktok-row.net/openapi/v1"


def get_jwt(secret: str) -> str:
    req = urllib.request.Request(
        JWT_AUTH_URL,
        headers={"Authorization": f"Bearer {secret}"},
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
        return resp.headers["x-jwt-token"]


def api_call(jwt: str, method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(
        f"{TIKA_BASE_URL}{path}",
        data=data,
        method=method,
        headers={"X-Jwt-Token": jwt, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
        return json.loads(resp.read())


def main():
    query = sys.argv[1] if len(sys.argv) > 1 else "给我讲一下nontt项目的poc业务联系人"

    print(">>> 获取 JWT ...")
    jwt = get_jwt(SECRET)

    print(">>> 创建会话 ...")
    conv = api_call(jwt, "POST", f"/tenants/{TENANT_ID}/conversations", {"conversation_name": query[:50]})
    conv_id = conv["data"]["conversation_id"]

    print(f">>> 发起对话 (conversation_id={conv_id}) ...\n")

    body = json.dumps({"query": query, "search_scope": ["knowledge", "lark_doc_search"]}).encode()
    req = urllib.request.Request(
        f"{TIKA_BASE_URL}/tenants/{TENANT_ID}/conversations/{conv_id}/chats",
        data=body,
        method="POST",
        headers={"X-Jwt-Token": jwt, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, context=ssl.create_default_context()) as resp:
        in_references = False
        for line in resp:
            text = line.decode("utf-8").strip()
            if text.startswith("event: references"):
                in_references = True
            elif text.startswith("data: ") and in_references:
                obj = json.loads(text[6:])
                print(json.dumps(obj, indent=2, ensure_ascii=False))
                in_references = False

    print("\nDone.")


if __name__ == "__main__":
    main()