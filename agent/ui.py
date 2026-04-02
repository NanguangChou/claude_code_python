"""终端 UI 模块 - 使用 rich 实现美观的中文终端界面"""

from __future__ import annotations

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.text import Text
from rich.table import Table
from rich.prompt import Confirm

console = Console()

# 主题色
ACCENT = "cyan"
SUCCESS = "green"
WARNING = "yellow"
ERROR = "red"
DIM = "dim"


def print_banner():
    """打印启动横幅"""
    banner = Text()
    banner.append("╔══════════════════════════════════════╗\n", style="bold cyan")
    banner.append("║       ", style="bold cyan")
    banner.append("⚡ Agent Code ", style="bold white")
    banner.append("v0.2.0", style="dim white")
    banner.append("         ║\n", style="bold cyan")
    banner.append("║    ", style="bold cyan")
    banner.append("轻量级 AI 编程助手", style="white")
    banner.append("             ║\n", style="bold cyan")
    banner.append("╚══════════════════════════════════════╝", style="bold cyan")
    console.print(banner)
    console.print()


def print_config_info(model: str, base_url: str, auto_approve: bool = False):
    """打印配置信息"""
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column(style="dim")
    table.add_column()
    table.add_row("模型:", model)
    table.add_row("API:", base_url)
    if auto_approve:
        table.add_row("模式:", "[bold yellow]BYPASS (自动批准所有操作)[/]")
    else:
        table.add_row("模式:", "标准 (写操作需确认)")
    table.add_row("输入 /help 查看命令, /quit 退出", "")
    console.print(Panel(table, border_style="dim", title="配置", title_align="left"))
    console.print()


def print_tool_call(tool_name: str, params: dict):
    """打印工具调用信息"""
    brief_params = {}
    for k, v in params.items():
        if isinstance(v, str) and len(v) > 80:
            brief_params[k] = v[:77] + "..."
        else:
            brief_params[k] = v

    param_str = ", ".join(f"{k}={repr(v)}" for k, v in brief_params.items())
    console.print(f"  [bold {ACCENT}]⚙ {tool_name}[/]({param_str})", highlight=False)


def print_tool_result(tool_name: str, result: str, success: bool = True):
    """打印工具执行结果"""
    color = SUCCESS if success else ERROR
    icon = "✓" if success else "✗"
    if len(result) > 2000:
        display = result[:1000] + f"\n  ... ({len(result)} 字符，已截断) ...\n" + result[-500:]
    else:
        display = result
    console.print(f"  [{color}]{icon}[/] {display}", highlight=False)


def print_assistant_text(text: str):
    """用 Markdown 渲染助手回复"""
    if text.strip():
        console.print()
        console.print(Markdown(text))
        console.print()


def print_error(message: str):
    """打印错误信息"""
    console.print(f"[bold {ERROR}]错误:[/] {message}")


def print_warning(message: str):
    """打印警告信息"""
    console.print(f"[{WARNING}]⚠ {message}[/]")


def print_info(message: str):
    """打印信息提示"""
    console.print(f"[{DIM}]{message}[/]")


def print_token_usage(input_tokens: int, output_tokens: int, total_context: int, max_tokens: int):
    """打印 token 使用状况"""
    ratio = total_context / max_tokens if max_tokens > 0 else 0
    bar_width = 20
    filled = int(ratio * bar_width)
    bar = "█" * filled + "░" * (bar_width - filled)

    color = SUCCESS if ratio < 0.7 else (WARNING if ratio < 0.9 else ERROR)
    console.print(
        f"  [{DIM}]tokens: 输入={input_tokens}, 输出={output_tokens}, "
        f"上下文=[{color}]{bar}[/] {total_context}/{max_tokens} ({ratio:.0%})[/]"
    )


def confirm_tool_execution(tool_name: str, params: dict) -> bool:
    """请求用户确认工具执行（非只读工具）"""
    console.print()
    console.print(f"[bold {WARNING}]⚠ 需要确认执行:[/]")
    print_tool_call(tool_name, params)
    try:
        return Confirm.ask(f"  [{WARNING}]允许执行?[/]", default=True)
    except (EOFError, KeyboardInterrupt):
        return False


def print_help():
    """打印帮助信息"""
    help_text = """
[bold cyan]可用命令:[/]
  [bold]/help[/]      显示此帮助信息
  [bold]/clear[/]     清除对话历史
  [bold]/tokens[/]    显示当前 token 使用量
  [bold]/cost[/]      显示本次会话费用估算
  [bold]/model[/]     显示当前模型和配置信息
  [bold]/compact[/]   手动触发上下文压缩
  [bold]/todos[/]     显示当前任务列表
  [bold]/memory[/]    显示项目记忆内容
  [bold]/init[/]      初始化项目记忆 (MEMORY.md)
  [bold]/quit[/]      退出程序
  [bold]Ctrl+C[/]     取消当前操作

[bold cyan]启动参数:[/]
  [bold]claude_py[/]          标准模式（写操作需确认）
  [bold]claude_py -y[/]       bypass 模式（自动批准所有操作）
  [bold]claude_py --yes[/]    同上

[bold cyan]使用提示:[/]
  - 直接输入问题或指令即可
  - 支持多行输入（按 Esc+Enter 换行）
  - Agent 会自动使用工具完成任务
  - 也可设置环境变量 AGENT_AUTO_APPROVE=1 启用 bypass
"""
    console.print(Panel(help_text.strip(), title="帮助", border_style="cyan"))
