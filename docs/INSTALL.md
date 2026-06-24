# Tika RAG Skill — 安装配置说明

## 安装

将 `tika-rag.skill` 文件拖入 Claude Code 的 Skills 目录即可：

```bash
mkdir -p ~/.agents/skills/tika-rag
cp scripts/search_tika.py ~/.agents/skills/tika-rag/scripts/
cp config/shared-config.json ~/.agents/skills/tika-rag/config/
cp SKILL.md ~/.agents/skills/tika-rag/
```

## 配置

**方式一（推荐）：使用共享配置**

将 `config/shared-config.json` 中的 `secret` 和 `tenant_id` 填好，随 skill 一同分发。

**方式二：使用环境变量**

```bash
export TIKA_SECRET="your_secret"
export TIKA_TENANT_ID="your_tenant_id"
```

## 网络要求

需要连接到飞书办公网或 VPN 才能访问 Tika API。
