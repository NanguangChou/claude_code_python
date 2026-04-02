#!/usr/bin/env python3
"""Agent Code - 轻量级 AI 编程助手
借鉴 Claude Code 设计哲学的 Python 实现
"""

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
from memory.project import load_memory


def _setup_prompt_session() -> PromptSession:
    """配置 prompt_toolkit 交互式输入"""
    history_dir = Path.home() / ".agent_code"
    history_dir.mkdir(exist_ok=True)
    history_file = history_dir / "history.txt"

    bindings = KeyBindings()

    @bindings.add(Keys.Escape, Keys.Enter)
    def _(event):
        """Alt+Enter 插入换行"""
        event.current_buffer.insert_text("\n")

    return PromptSession(
        history=FileHistory(str(history_file)),
        key_bindings=bindings,
        multiline=False,
        enable_history_search=True,
    )


def _handle_command(command: str, session: AgentSession) -> bool:
    """处理斜杠命令，返回 True 表示已处理"""
    cmd = command.strip().lower()

    if cmd == "/help":
        print_help()
        return True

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

    if cmd == "/compact":
        print_info("手动触发压缩将在下次对话时执行")
        from agent.context import micro_compact
        session.messages = micro_compact(session.messages)
        print_info(f"微压缩完成，当前 {len(session.messages)} 条消息")
        return True

    if cmd == "/todos":
        todos = get_todos()
        if not todos:
            print_info("当前没有任务")
        else:
            status_icons = {"pending": "○", "in_progress": "◉", "completed": "✓", "cancelled": "✗"}
            for t in todos.values():
                icon = status_icons.get(t["status"], "?")
                console.print(f"  {icon} [{t['status']}] {t['content']}")
        return True

    if cmd == "/memory":
        content = load_memory()
        if content:
            console.print(content)
        else:
            print_info("项目记忆为空（未找到 MEMORY.md）")
        return True

    return False


async def main():
    """主入口"""
    print_banner()

    errors = config.validate()
    if errors:
        for e in errors:
            print_error(e)
        console.print("\n请在 .env 文件或环境变量中配置以上项目。参考 .env.example")
        sys.exit(1)

    register_all_tools()
    tool_names = [t.name for t in registry.all_tools()]
    print_info(f"已加载 {len(tool_names)} 个工具: {', '.join(tool_names)}")

    print_config_info(config.model, config.base_url)

    session = AgentSession()
    prompt_session = _setup_prompt_session()

    # REPL 循环 - 使用 prompt_async 避免嵌套事件循环
    while True:
        try:
            with patch_stdout():
                user_input = (await prompt_session.prompt_async("你> ")).strip()
            if not user_input:
                continue

            if user_input.startswith("/"):
                if _handle_command(user_input, session):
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


if __name__ == "__main__":
    asyncio.run(main())
