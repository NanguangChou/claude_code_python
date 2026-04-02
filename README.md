# Agent Code - 轻量级 AI 编程助手

借鉴 Claude Code 设计哲学的 Python 实现，支持 OpenAI 兼容 API。

[English](README_EN.md) | 中文

## 核心特性

- **Agent 循环**: TAOR 模式（思考 → 行动 → 观察 → 重复），流式输出
- **8 个内置工具**: Bash、文件读写编辑、Grep、Glob、任务管理、记忆写入
- **安全防线**: Bash 危险命令拦截、工作区沙箱、写操作需确认
- **并行工具执行**: 只读工具自动并行，写入工具串行执行
- **动态系统提示词**: 自动注入环境上下文、项目记忆、Git 状态
- **上下文压缩**: 两级自动压缩策略（微压缩 + 全量摘要），长会话不断档
- **项目记忆**: MEMORY.md 长期记忆，Agent 可主动读写，跨会话保持
- **全局 CLI**: `pip install` 后在任意目录运行 `claude_py` 启动
- **Bypass 模式**: `--yes` 参数或环境变量跳过所有写操作确认

## 安装

### 方式一：全局安装（推荐）

```bash
# 克隆项目
git clone <repo-url> && cd claude_code_python

# 创建虚拟环境（推荐）
python -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

# 开发模式安装（安装后可在任意目录使用）
pip install -e .

# 配置 API（全局配置，一次设置即可）
mkdir -p ~/.agent_code
cat > ~/.agent_code/.env << 'EOF'
LLM_BASE_URL=https://your-api.com
LLM_API_KEY=your-key-here
LLM_MODEL=gpt-4o
EOF

# 在任意项目目录使用
cd ~/my-project
claude_py          # 标准模式
claude_py -y       # bypass 模式（自动批准所有操作）
```

### 方式二：直接运行

```bash
# 安装依赖
pip install -r requirements.txt

# 配置环境变量（在项目目录创建 .env）
cp .env.example .env
# 编辑 .env 文件，填入你的 API 配置

# 启动
python main.py
```

## 使用方式

```bash
claude_py              # 标准模式：写操作需确认
claude_py --yes        # bypass 模式：自动批准所有操作
claude_py -y           # 同上，简写
```

当前目录即为工作区（文件读写沙箱边界），`cd` 到目标项目后运行即可。

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_BASE_URL` | API 基础地址（不带 `/v1`） | `https://api.openai.com` |
| `LLM_API_KEY` | API 密钥 | (必填) |
| `LLM_MODEL` | 模型名称 | `gpt-4o` |
| `LLM_MAX_TOKENS` | 最大上下文 token 数 | `128000` |
| `LLM_TEMPERATURE` | 温度参数 | `0` |
| `AGENT_AUTO_APPROVE` | 自动批准写入操作（`1`/`true`/`yes`） | `false` |

### .env 配置文件搜索顺序

1. **当前工作目录** `./.env` — 项目级配置，优先级最高
2. **全局配置目录** `~/.agent_code/.env` — 全局 API 配置
3. 系统 `dotenv` 默认加载

项目目录的 `.env` 覆盖全局配置，适合在不同项目中使用不同模型/API。

## 交互命令

| 命令 | 说明 |
|------|------|
| `/help` | 显示帮助信息 |
| `/clear` | 清除对话历史 |
| `/tokens` | 显示 token 使用量 |
| `/cost` | 显示本次会话费用估算 |
| `/model` | 显示当前模型和配置信息 |
| `/compact` | 手动触发上下文压缩 |
| `/todos` | 显示当前任务列表 |
| `/memory` | 显示项目记忆内容 |
| `/init` | 初始化项目记忆 (MEMORY.md) |
| `/quit` | 退出程序 |
| `Ctrl+C` | 取消当前操作 |

## 内置工具

| 工具 | 说明 | 权限 |
|------|------|------|
| `bash` | 执行 shell 命令（带危险命令拦截） | 需确认 |
| `file_read` | 读取文件（1MB 大小限制） | 自动放行 |
| `file_write` | 写入/创建文件（工作区沙箱） | 需确认 |
| `file_edit` | 字符串替换编辑（工作区沙箱） | 需确认 |
| `grep` | 内容搜索（支持正则，优先用 rg） | 自动放行 |
| `glob` | 文件名模式匹配 | 自动放行 |
| `todo_write` | 任务列表管理 | 需确认 |
| `memory_write` | 更新项目记忆 (MEMORY.md) | 需确认 |

## 安全机制

### Bash 危险命令拦截

以下操作会被自动拦截，不会执行：

- 递归删除根目录/家目录 (`rm -rf /`, `rm -rf ~`)
- 磁盘格式化 (`dd if=`, `mkfs`)
- Fork bomb
- Git 强制推送到主分支 (`git push --force main`)
- 硬重置 (`git reset --hard`)
- 命令中包含明文密码、API 密钥、AWS Key
- 从网络管道执行脚本 (`curl ... | sh`)

### 工作区沙箱

文件写入和编辑操作限制在工作区目录（启动时的当前目录）内，防止意外修改系统文件。文件读取不受此限制。

### Bypass 模式

启用后跳过所有写操作确认，适合信任场景下的自动化工作流：

- 命令行：`claude_py --yes` 或 `claude_py -y`
- 环境变量：`AGENT_AUTO_APPROVE=1`
- 启动时配置面板会明确显示当前模式

## 项目记忆

使用 `/init` 命令初始化，或手动创建 `MEMORY.md`：

```markdown
# 项目记忆

## 项目信息
- 这是一个 Python Web 应用
- 使用 FastAPI 框架

## 开发约定
- 使用中文注释
- 遵循 PEP 8 规范
```

Agent 每次对话自动读取 MEMORY.md 内容，也可以通过 `memory_write` 工具主动更新。

## 设计哲学

本项目借鉴 Claude Code 的核心 harness 工程设计：

1. **少脚手架，多模型** - 核心是简单的 while-true 循环，信任模型推理
2. **流式优先** - 逐 token 流式输出，自动过滤深度思考标签
3. **工具驱动** - 模型通过 function calling 调用工具，结果回传循环
4. **默认封闭** - 安全优先，危险命令拦截 + 工作区沙箱 + 写操作确认
5. **并行执行** - 只读工具自动并行，写入工具保证串行
6. **动态提示词** - 系统提示词动态组装，包含项目记忆和环境上下文
7. **上下文压缩** - 自动追踪 token 用量，两级渐进式压缩

## 许可证

[MIT](LICENSE)
