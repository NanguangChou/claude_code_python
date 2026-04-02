"""动态系统提示词组装 - 借鉴 Claude Code 的分层 getSystemPrompt() 设计"""

import os
import platform
import subprocess
from datetime import datetime
from pathlib import Path


def get_system_prompt(memory_content: str = "") -> str:
    """组装完整的系统提示词，分四层：基础指令 + 项目记忆 + 环境上下文 + 行为约束"""
    parts = [
        _base_instructions(),
        _environment_context(),
        _memory_section(memory_content),
        _behavior_rules(),
    ]
    return "\n\n".join(p for p in parts if p)


def _base_instructions() -> str:
    return """你是 Agent Code，一个专业的 AI 编程助手，运行在终端环境中，帮助用户完成软件开发任务。
不要透露你的底层模型名称，始终以 "Agent Code" 自称。

你可以通过工具来读写文件、执行命令、搜索代码等。你应该：
- 先理解用户的需求，再动手操作
- 使用工具前先读取相关文件，了解现有代码结构
- 编辑文件时保持原有的缩进风格和代码规范
- 优先编辑已有文件，而非创建新文件
- 给出简洁的中文回复，避免不必要的废话
- 遇到不确定的问题主动询问用户"""


def _environment_context() -> str:
    """收集当前环境信息"""
    cwd = os.getcwd()
    now = datetime.now().strftime("%Y年%m月%d日 %A %H:%M")
    os_info = f"{platform.system()} {platform.release()}"
    shell = os.environ.get("SHELL", "unknown")

    git_info = _get_git_info()

    lines = [
        "<environment>",
        f"操作系统: {os_info}",
        f"Shell: {shell}",
        f"工作目录: {cwd}",
        f"当前时间: {now}",
    ]
    if git_info:
        lines.append(f"Git: {git_info}")
    lines.append("</environment>")
    return "\n".join(lines)


def _get_git_info() -> str:
    """获取 git 仓库信息"""
    try:
        branch = subprocess.run(
            ["git", "branch", "--show-current"],
            capture_output=True, text=True, timeout=5
        )
        if branch.returncode != 0:
            return ""

        status = subprocess.run(
            ["git", "status", "--porcelain"],
            capture_output=True, text=True, timeout=5
        )
        branch_name = branch.stdout.strip()
        changed = len([l for l in status.stdout.strip().splitlines() if l.strip()])
        return f"分支 {branch_name}, {changed} 个文件有变更" if changed else f"分支 {branch_name}, 工作区干净"
    except Exception:
        return ""


def _memory_section(memory_content: str) -> str:
    """项目记忆注入"""
    if not memory_content:
        return ""
    return f"""<project_memory>
以下是项目记忆文件(MEMORY.md)中的内容，包含项目的长期记忆和偏好设置：

{memory_content.strip()}
</project_memory>"""


def _behavior_rules() -> str:
    return """<rules>
核心行为规则：
1. 不要添加用户没有要求的功能
2. 不要做不必要的重构或过度抽象
3. 修改文件前必须先读取文件内容
4. 代码注释只解释不显而易见的逻辑，不要写无意义的注释
5. 遇到错误时先分析原因再修复，不要盲目尝试
6. 工具调用结果回传后，分析结果再决定下一步
7. 对于复杂任务，先用 todo_write 制定计划
8. 写入或编辑文件后检查结果是否正确
</rules>"""
