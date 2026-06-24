<div align="center">

<img src="https://img.shields.io/badge/Claude%20Code-Skill-8A2BE2?style=for-the-badge&logo=anthropic&logoColor=white" alt="Claude Code Skill">
<img src="https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
<img src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge" alt="MIT License">

</div>

<br>

<div align="center">

```
╔══════════════════════════════════════════════════════════════╗
║                                                              ║
║   ████████╗██╗██╗  ██╗ █████╗     ██████╗  █████╗  ██████╗  ║
║   ╚══██╔══╝██║██║ ██╔╝██╔══██╗    ██╔══██╗██╔══██╗██╔════╝  ║
║      ██║   ██║█████╔╝ ███████║    ██████╔╝███████║██║  ███╗ ║
║      ██║   ██║██╔═██╗ ██╔══██║    ██╔══██╗██╔══██║██║   ██║ ║
║      ██║   ██║██║  ██╗██║  ██║    ██║  ██║██║  ██║╚██████╔╝ ║
║      ╚═╝   ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝    ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝  ║
║                                                              ║
║           Claude Code Skill · Enterprise RAG Toolkit         ║
╚══════════════════════════════════════════════════════════════╝
```

</div>

<br>

#

<p align="center">
  <b>Tika RAG Skill</b> 是一个 Claude Code 技能插件，将字节跳动内部的 <b>Tika 知识库</b> 接入 AI 编程助手，让 Agent 自动检索企业文档、项目资料、POC 业务联系人、技术文档等内容，实现真正的 <b>企业级 RAG（检索增强生成）</b>。
</p>

<br>

---

## 工作流程

```
┌──────────┐     ┌─────────────────┐     ┌──────────────┐     ┌─────────────┐
│  USER    │     │  CLAUDE CODE    │     │  TIKA API    │     │  KNOWLEDGE  │
│  提问    │ ──▶ │  加载 Skill     │ ──▶ │  JWT 认证     │ ──▶ │  BASE +     │
│          │     │  执行脚本       │     │  创建会话     │     │  LARK DOCS  │
└──────────┘     └─────────────────┘     └──────────────┘     └─────────────┘
                                                                     │
                                              ┌──────────────────────┘
                                              ▼
┌──────────┐     ┌─────────────────┐     ┌──────────────┐
│  USER    │     │  CLAUDE CODE    │     │  SSE STREAM  │
│  获得    │ ◀── │  合成回答       │ ◀── │  检索结果 +  │
│  答案    │     │  引用来源       │     │  LLM 摘要     │
└──────────┘     └─────────────────┘     └──────────────┘
```

**三步完成检索：**

1. **JWT 认证** — 用 Service Account Secret 换取临时 Token
2. **创建会话** — 在 Tika 平台创建一次性的查询上下文
3. **SSE 流式对话** — 同时搜索知识库 + 飞书文档，实时返回结构化结果

---

## 特性

<table>
<tr>
<td width="50%">

### 智能检索

- 同时搜索 **知识库** 和 **飞书文档**
- 双通道评分：embedding recall + refine rerank
- 自动过滤、排序、截断

</td>
<td width="50%">

### 零依赖

- 纯 Python 标准库，无需 pip install
- 单文件脚本，可直接分发
- 输出标准 JSON，方便任意语言解析

</td>
</tr>
<tr>
<td>

### 企业就绪

- JWT 认证 + Service Account
- 多级配置（CLI > 环境变量 > 配置文件）
- 办公网/VPN 安全通道

</td>
<td>

### Claude Code 深度集成

- 自动触发：Agent 感知到内部知识问题时自动调用
- 一键安装：复制 skill 文件即可
- 结构化输出：References + Summary 双输出

</td>
</tr>
</table>

---

## 快速开始

### 1. 获取凭证

联系 Tika 平台管理员获取 `Service Account` 和 `Secret`。

### 2. 安装 Skill

```bash
# 创建 skill 目录
mkdir -p ~/.agents/skills/tika-rag/{scripts,config}

# 复制文件
cp scripts/search_tika.py ~/.agents/skills/tika-rag/scripts/
cp config/shared-config.json ~/.agents/skills/tika-rag/config/
cp docs/SKILL.md ~/.agents/skills/tika-rag/

# 赋予执行权限
chmod +x ~/.agents/skills/tika-rag/scripts/search_tika.py
```

### 3. 配置凭证

```bash
# 编辑配置文件，填入你的 secret 和 tenant_id
vim ~/.agents/skills/tika-rag/config/shared-config.json
```

```json
{
  "secret": "your_actual_secret_here",
  "tenant_id": "1137130348292",
  "jwt_url": "https://cloud-i18n.bytedance.net/auth/api/v1/jwt",
  "base_url": "https://tiksearch.tiktok-row.net/openapi/v1"
}
```

### 4. 使用

在 Claude Code 中直接提问内部问题，Agent 会自动调用 Tika 检索：

```
你：nontt 项目的 POC 业务联系人是谁？

Agent：🔍 正在检索 Tika 知识库...

## nontt 项目 POC 业务联系人

根据知识库检索结果，nontt 项目的 POC 业务联系人为：

| 角色 | 姓名 |
|------|------|
| **业务负责人** | 张三 |
| **技术 POC** | 李四 |

> 📎 来源：[nontt 项目业务联系人清单](https://...) · recall_score: 0.98
```

也可以命令行直接调试：

```bash
python3 ~/.agents/skills/tika-rag/scripts/search_tika.py "你的查询问题"
```

---

## 命令行参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `--min-score` | `0.5` | 最低 refined_score 阈值，降低获取更多结果 |
| `--max-content-length` | `3000` | 每个 chunk 最大字符数 |
| `--max-refs` | `10` | 最多返回的引用数量 |
| `--timeout` | `30` | 请求超时秒数 |
| `--no-summary` | off | 跳过 LLM 摘要，仅返回原始 chunk |
| `--config` | 自动检测 | 指定配置文件路径 |
| `--secret` | — | 直接传入 Secret |
| `--debug-config` | off | 打印配置诊断信息 |

---

## 输出格式

脚本向 stdout 输出单个 JSON 对象：

```json
{
  "query": "nontt项目 POC 业务联系人",
  "references": [
    {
      "index": 1,
      "title": "nontt 项目业务联系人清单",
      "doc_id": "doc_abc123",
      "url": "https://internal-lark.com/doc/abc123",
      "source": "knowledge",
      "doc_path": "/Business/nontt/contacts",
      "recall_score": 1.12,
      "refined_score": 0.92,
      "content": "nontt 项目的 POC 业务联系人为张三...",
      "content_truncated": false
    }
  ],
  "reference_count": 5,
  "summary": "根据知识库检索结果，nontt 项目的 POC 业务联系人为张三...",
  "error": null
}
```

### 关键字段说明

| 字段 | 含义 |
|------|------|
| `recall_score` | 初始检索相似度（embedding dot-product），值越高越相关 |
| `refined_score` | **重排序后的相关性分数**（0-1 归一化），更可靠 |
| `content_truncated` | 为 `true` 时说明 chunk 被截断，可访问 `url` 查看全文 |
| `summary` | Tika 自身的 LLM 总结，便于快速了解主题 |
| `error` | 非 `null` 表示检索失败，包含错误码和描述 |

---

## 配置层级

多级配置让你在不同场景中灵活切换：

```
┌────────────────────────────────────────┐
│  CLI 参数 (--secret, --config)         │  ← 最高优先级
├────────────────────────────────────────┤
│  环境变量 (TIKA_SECRET, TIKA_TENANT_ID) │
├────────────────────────────────────────┤
│  Skill 包内配置 (config/shared-config)  │  ← 团队分发推荐
├────────────────────────────────────────┤
│  本地配置 (~/.openclaw/tika-rag.json)   │  ← 最低优先级
└────────────────────────────────────────┘
```

---

## 项目结构

```
tika-rag-skill/
├── scripts/
│   ├── search_tika.py          # 🔥 核心检索脚本（零依赖）
│   └── examples/
│       ├── call_tika.py        # 调试用：完整 SSE 流打印
│       └── call_tika_raw.py    # 调试用：原始 API 输出
├── config/
│   └── shared-config.example.json  # 配置文件模板
├── docs/
│   ├── SKILL.md                # Skill 定义文件（Claude Code 读取）
│   └── INSTALL.md              # 安装配置指南
├── evals/
│   └── evals.json              # 评测用例
├── .github/
│   └── workflows/              # CI 配置
├── .env.example                # 环境变量模板
├── .gitignore
└── README.md
```

---

## 错误处理

所有错误都在 JSON 的 `error` 字段中返回，不会静默失败：

| 错误码 | 含义 | 处理建议 |
|--------|------|----------|
| `AUTH_FAILED` | JWT 认证失败 | 检查网络/VPN，确认 Secret 有效 |
| `CONVERSATION_FAILED` | 无法创建会话 | 重试；可能为临时故障 |
| `CHAT_FAILED` | SSE 流请求失败 | 简化查询重试 |
| `TIMEOUT` | 请求超时 | 增加 `--timeout` 参数 |
| `CONFIG_ERROR` | 配置缺失 | 设置环境变量或配置文件 |
| `UNEXPECTED` | 未知错误 | 查看 message 内容 |

---

## 适用场景

- 查询项目 POC 业务联系人
- 检索技术文档和架构方案
- 查找政策文件和合规文档
- 搜索会议纪要和决策记录
- 内部培训资料和操作手册
- 任何存储在飞书文档和 Tika 知识库中的内容

---

## License

MIT © 2025

---

<div align="center">

**Built with ❤️ for the ByteDance Internal Developer Community**

</div>
