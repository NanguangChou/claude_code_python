#!/usr/bin/env python3
"""Agent Code - 轻量级 AI 编程助手
借鉴 Claude Code 设计哲学的 Python 实现
"""

import argparse
import asyncio
import sys

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.keys import Keys
from prompt_toolkit.patch_stdout import patch_stdout
from pathlib import Path

from agent.config import config
from agent.core import AgentSession
from agent.context import estimate_tokens
from agent.ui import (
    console,
    print_banner,
    print_config_info,
    print_error,
    print_info,
    print_help,
    print_warning,
)
from tools.base import register_all_tools, registry
from tools.todo import get_todos
from memory.project import load_memory, save_memory, get_memory_path


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="claude_py",
        description="Agent Code - 轻量级 AI 编程助手",
    )
    parser.add_argument(
        "-y", "--yes",
        action="store_true",
        help="bypass 模式：自动批准所有写入操作，不询问确认",
    )
    return parser.parse_args()


def _setup_prompt_session() -> PromptSession:
    """配置 prompt_toolkit 交互式输入"""
    history_dir = Path.home() / ".agent_code"
    history_dir.mkdir(exist_ok=True)
    history_file = history_dir / "history.txt"

    bindings = KeyBindings()

    @bindings.add(Keys.Escape, Keys.Enter)
    def _(event):
        event.current_buffer.insert_text("\n")

    return PromptSession(
        history=FileHistory(str(history_file)),
        key_bindings=bindings,
        multiline=False,
        enable_history_search=True,
    )


_MEMORY_TEMPLATE = """# 项目记忆

## 项目信息
- 项目名称：
- 技术栈：
- 简要说明：

## 开发约定
- 语言偏好：中文
- 代码风格：

## 注意事项
-
"""


def _handle_command(command: str, session: AgentSession) -> bool | str:
    """处理斜杠命令，返回 True 表示已处理，'quit' 表示退出"""
    cmd = command.strip().lower()

    if cmd == "/help":
        print_help()
        return True

    if cmd in ("/quit", "/exit"):
        return "quit"

    if cmd == "/clear":
        session.clear_history()
        print_info("对话历史已清除")
        return True

    if cmd == "/tokens":
        ctx_tokens = estimate_tokens(session.messages)
        ratio = ctx_tokens / config.max_tokens if config.max_tokens > 0 else 0
        console.print(f"  上下文 token: {ctx_tokens} / {config.max_tokens} ({ratio:.1%})")
        console.print(f"  累计输入: {session.total_input_tokens}, 累计输出: {session.total_output_tokens}")
        console.print(f"  消息数: {len(session.messages)}")
        return True

    if cmd == "/cost":
        input_cost = session.total_input_tokens / 1_000_000 * 5
        output_cost = session.total_output_tokens / 1_000_000 * 15
        total_cost = input_cost + output_cost
        console.print(f"  [bold]本次会话费用估算[/]（参考价，实际以服务商计费为准）")
        console.print(f"  输入: {session.total_input_tokens:,} tokens ≈ ${input_cost:.4f}")
        console.print(f"  输出: {session.total_output_tokens:,} tokens ≈ ${output_cost:.4f}")
        console.print(f"  合计: ≈ ${total_cost:.4f}")
        return True

    if cmd == "/model":
        console.print(f"  模型: {config.model}")
        console.print(f"  API:  {config.base_url}")
        console.print(f"  上下文窗口: {config.max_tokens:,} tokens")
        console.print(f"  温度: {config.temperature}")
        console.print(f"  工作区: {config.workspace_root}")
        console.print(f"  自动批准: {'是' if config.auto_approve else '否'}")
        return True

    if cmd == "/compact":
        from agent.context import micro_compact
        before = len(session.messages)
        session.messages = micro_compact(session.messages)
        print_info(f"微压缩完成: {before} → {len(session.messages)} 条消息")
        return True

    if cmd == "/todos":
        todos = get_todos()
        if not todos:
            print_info("当前没有任务")
        else:
            status_icons = {"pending": "○", "in_progress": "◉", "completed": "✓", "cancelled": "✗"}
            for t in todos.values():
                icon = status_icons.get(t.get("status", ""), "?")
                console.print(f"  {icon} [{t.get('status', '?')}] {t.get('content', '(无描述)')}")
        return True

    if cmd == "/memory":
        content = load_memory()
        if content:
            from rich.markdown import Markdown
            console.print(Markdown(content))
        else:
            print_info("项目记忆为空（未找到 MEMORY.md）")
        return True

    if cmd == "/init":
        mem_path = get_memory_path()
        if mem_path.exists():
            print_warning(f"MEMORY.md 已存在: {mem_path}")
            console.print("  使用 /memory 查看内容，或让 Agent 帮你更新")
        else:
            save_memory(_MEMORY_TEMPLATE)
            print_info(f"已创建项目记忆模板: {mem_path}")
            console.print("  请编辑 MEMORY.md 填入项目信息，Agent 每次对话会自动读取")
        return True

    return False


async def main():
    """主入口"""
    args = _parse_args()

    # --yes 命令行参数覆盖配置
    if args.yes:
        config.auto_approve = True

    print_banner()

    errors = config.validate()
    if errors:
        for e in errors:
            print_error(e)
        console.print("\n请在 .env 文件或环境变量中配置以上项目。")
        console.print("全局配置: ~/.agent_code/.env  项目配置: ./.env")
        sys.exit(1)

    register_all_tools()
    tool_names = [t.name for t in registry.all_tools()]
    print_info(f"已加载 {len(tool_names)} 个工具: {', '.join(tool_names)}")

    print_config_info(config.model, config.base_url, config.auto_approve)

    session = AgentSession()
    prompt_session = _setup_prompt_session()

    while True:
        try:
            with patch_stdout():
                user_input = (await prompt_session.prompt_async("你> ")).strip()
            if not user_input:
                continue

            if user_input.startswith("/"):
                result = _handle_command(user_input, session)
                if result == "quit":
                    console.print("[cyan]再见！[/]")
                    break
                if result:
                    continue

            console.print()
            await session.chat(user_input)

        except KeyboardInterrupt:
            console.print("\n[dim]（按 Ctrl+C 再次退出，或继续输入）[/]")
            try:
                with patch_stdout():
                    await prompt_session.prompt_async("你> ")
            except (KeyboardInterrupt, EOFError):
                console.print("\n[cyan]再见！[/]")
                break
            continue
        except EOFError:
            console.print("\n[cyan]再见！[/]")
            break
        except Exception as e:
            print_error(f"发生错误: {e}")
            import traceback
            console.print(f"[dim]{traceback.format_exc()}[/]")


def cli_entry():
    """console_scripts 入口点（同步）"""
    asyncio.run(main())


if __name__ == "__main__":
    cli_entry()
