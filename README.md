# Agent Code - 轻量级 AI 编程助手

借鉴 Claude Code 设计哲学的 Python 实现，支持 OpenAI 兼容 API。

## 核心特性

- **Agent 循环**: TAOR 模式（思考 → 行动 → 观察 → 重复），流式输出
- **7 个内置工具**: Bash、文件读写编辑、Grep、Glob、任务管理
- **动态系统提示词**: 自动注入环境上下文、项目记忆
- **上下文压缩**: 两级自动压缩策略，长会话不断档
- **权限控制**: 写入操作需用户确认，支持自动批准模式
- **项目记忆**: MEMORY.md 长期记忆，跨会话保持

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量（复制并编辑 .env）
cp .env.example .env
# 编辑 .env 文件，填入你的 API 配置

# 启动
python main.py
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_BASE_URL` | API 基础地址（不带 `/v1`） | `https://api.openai.com` |
| `LLM_API_KEY` | API 密钥 | (必填) |
| `LLM_MODEL` | 模型名称 | `gpt-4o` |
| `LLM_MAX_TOKENS` | 最大上下文 token 数 | `128000` |
| `LLM_TEMPERATURE` | 温度参数 | `0` |
| `AGENT_AUTO_APPROVE` | 自动批准写入操作 | `false` |

## 交互命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助信息 |
| `/clear` | 清除对话历史 |
| `/tokens` | 显示 token 使用量 |
| `/compact` | 手动触发上下文压缩 |
| `/todos` | 显示当前任务列表 |
| `/memory` | 显示项目记忆内容 |
| `Ctrl+C` | 取消当前操作 |

## 内置工具

| 工具 | 说明 | 权限 |
|------|------|------|
| `bash` | 执行 shell 命令 | 需确认 |
| `file_read` | 读取文件 | 自动放行 |
| `file_write` | 写入/创建文件 | 需确认 |
| `file_edit` | 字符串替换编辑 | 需确认 |
| `grep` | 内容搜索（支持正则） | 自动放行 |
| `glob` | 文件名模式匹配 | 自动放行 |
| `todo_write` | 任务列表管理 | 需确认 |

## 项目记忆

在项目根目录创建 `MEMORY.md` 文件，Agent 会在每次对话时读取其中的内容作为长期记忆。

```markdown
# 项目记忆

## 项目信息
- 这是一个 Python Web 应用
- 使用 FastAPI 框架

## 偏好
- 使用中文注释
- 遵循 PEP 8 规范
```

## 设计哲学

本项目借鉴 Claude Code 的核心设计思想：

1. **少脚手架，多模型** - 核心是简单的 while-true 循环，信任模型推理
2. **流式优先** - 逐 token 流式输出，用户体验流畅
3. **工具驱动** - 模型通过 function calling 调用工具，结果回传循环
4. **动态提示词** - 系统提示词动态组装，包含项目记忆和环境上下文
5. **上下文压缩** - 自动追踪 token 用量，接近上限时自动压缩
