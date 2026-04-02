# Agent Code - Lightweight AI Coding Assistant

A Python implementation inspired by Claude Code's design philosophy, compatible with OpenAI-style APIs.

English | [中文](README_CN.md)

## Features

- **Agent Loop**: TAOR pattern (Think → Act → Observe → Repeat) with streaming output
- **8 Built-in Tools**: Bash, file read/write/edit, Grep, Glob, task management, memory write
- **Safety Guardrails**: Dangerous command interception, workspace sandbox, write confirmation
- **Parallel Tool Execution**: Read-only tools run in parallel, write tools run sequentially
- **Dynamic System Prompts**: Auto-injects environment context, project memory, Git status
- **Context Compression**: Two-tier auto-compression (micro-compaction + full summary)
- **Project Memory**: MEMORY.md for persistent cross-session memory, readable and writable by the agent
- **Global CLI**: Run `claude_py` from any directory after `pip install`
- **Bypass Mode**: `--yes` flag or env var to skip all write confirmations

## Installation

### Option 1: Global Install (Recommended)

```bash
# Clone the project
git clone <repo-url> && cd claude_code_python

# Create virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate    # Linux/macOS
# .venv\Scripts\activate     # Windows

# Install in development mode (available globally after install)
pip install -e .

# Configure API (global config, set once)
mkdir -p ~/.agent_code
cat > ~/.agent_code/.env << 'EOF'
LLM_BASE_URL=https://your-api.com
LLM_API_KEY=your-key-here
LLM_MODEL=gpt-4o
EOF

# Use in any project directory
cd ~/my-project
claude_py          # Standard mode
claude_py -y       # Bypass mode (auto-approve all operations)
```

### Option 2: Run Directly

```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API settings

# Start
python main.py
```

## Usage

```bash
claude_py              # Standard mode: write operations require confirmation
claude_py --yes        # Bypass mode: auto-approve all operations
claude_py -y           # Same as above, shorthand
```

The current directory becomes the workspace (file read/write sandbox boundary). Just `cd` to your target project and run.

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LLM_BASE_URL` | API base URL (without `/v1` suffix) | `https://api.openai.com` |
| `LLM_API_KEY` | API key | (required) |
| `LLM_MODEL` | Model name | `gpt-4o` |
| `LLM_MAX_TOKENS` | Max context token count | `128000` |
| `LLM_TEMPERATURE` | Temperature parameter | `0` |
| `AGENT_AUTO_APPROVE` | Auto-approve write operations (`1`/`true`/`yes`) | `false` |

### .env File Search Order

1. **Current working directory** `./.env` — project-level config, highest priority
2. **Global config directory** `~/.agent_code/.env` — global API config
3. System `dotenv` default

Project `.env` overrides global config, useful for different models/APIs across projects.

## Slash Commands

| Command | Description |
|---------|-------------|
| `/help` | Show help information |
| `/clear` | Clear conversation history |
| `/tokens` | Show token usage |
| `/cost` | Show estimated session cost |
| `/model` | Show current model and config info |
| `/compact` | Manually trigger context compression |
| `/todos` | Show current task list |
| `/memory` | Show project memory contents |
| `/init` | Initialize project memory (MEMORY.md) |
| `/quit` | Exit the program |
| `Ctrl+C` | Cancel current operation |

## Built-in Tools

| Tool | Description | Permission |
|------|-------------|------------|
| `bash` | Execute shell commands (with dangerous command interception) | Requires confirmation |
| `file_read` | Read files (1MB size limit) | Auto-approved |
| `file_write` | Write/create files (workspace sandbox) | Requires confirmation |
| `file_edit` | String replacement editing (workspace sandbox) | Requires confirmation |
| `grep` | Content search (regex support, prefers `rg`) | Auto-approved |
| `glob` | Filename pattern matching | Auto-approved |
| `todo_write` | Task list management | Requires confirmation |
| `memory_write` | Update project memory (MEMORY.md) | Requires confirmation |

## Safety Mechanisms

### Dangerous Command Interception

The following operations are automatically blocked:

- Recursive deletion of root/home (`rm -rf /`, `rm -rf ~`)
- Disk formatting (`dd if=`, `mkfs`)
- Fork bombs
- Git force push to main/master (`git push --force main`)
- Hard reset (`git reset --hard`)
- Plaintext passwords, API keys, AWS keys in commands
- Piping remote scripts to shell (`curl ... | sh`)

### Workspace Sandbox

File write and edit operations are restricted to the workspace directory (current directory at startup), preventing accidental modification of system files. File reads are not restricted.

### Bypass Mode

Skips all write operation confirmations, suitable for trusted automation workflows:

- CLI flag: `claude_py --yes` or `claude_py -y`
- Environment variable: `AGENT_AUTO_APPROVE=1`
- The startup config panel clearly shows the current mode

## Project Memory

Initialize with the `/init` command, or manually create `MEMORY.md`:

```markdown
# Project Memory

## Project Info
- This is a Python web application
- Uses the FastAPI framework

## Development Conventions
- Use English comments
- Follow PEP 8 standards
```

The agent automatically reads MEMORY.md at the start of each conversation, and can proactively update it via the `memory_write` tool.

## Design Philosophy

This project draws from the core harness engineering design of Claude Code:

1. **Less scaffolding, more model** — The core is a simple while-true loop, trusting model reasoning
2. **Streaming first** — Token-by-token streaming output, auto-filters deep thinking tags
3. **Tool-driven** — Model invokes tools via function calling, results feed back into the loop
4. **Fail-closed by default** — Safety first: dangerous command interception + workspace sandbox + write confirmation
5. **Parallel execution** — Read-only tools auto-parallelize, write tools run sequentially
6. **Dynamic prompts** — System prompts assembled dynamically with project memory and environment context
7. **Context compression** — Auto-tracks token usage, two-tier progressive compression

## License

[MIT](LICENSE)
